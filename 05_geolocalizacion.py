from __future__ import annotations

import csv
import ipaddress
from datetime import datetime, timezone
from pathlib import Path

import requests

from common import RESULTS_DIR, TIMEOUT, USER_AGENT, pause

def collect_ips() -> list[str]:
    found: set[str] = set()

    subdomains_path = RESULTS_DIR / "subdominios.csv"
    if subdomains_path.exists():
        with subdomains_path.open("r", encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                value = (row.get("ip") or "").strip()
                if value:
                    found.add(value)

    dns_path = RESULTS_DIR / "dns_records.csv"
    if dns_path.exists():
        with dns_path.open("r", encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                if row.get("tipo") in {"A", "AAAA"}:
                    value = (row.get("valor") or "").strip()
                    if value:
                        found.add(value)

    public = []
    for value in found:
        try:
            address = ipaddress.ip_address(value)
        except ValueError:
            continue
        if address.is_global:
            public.append(str(address))
    return sorted(public)

def main() -> None:
    ips = collect_ips()
    if not ips:
        raise SystemExit(
            "No se encontraron IP públicas. Ejecuta primero 01_dns_ct.py."
        )

    session = requests.Session()
    session.headers.update({
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    })

    rows = []
    timestamp = datetime.now(timezone.utc).isoformat()

    for index, ip in enumerate(ips[:100], start=1):
        print(f"[{index}/{min(len(ips), 100)}] Geolocalizando {ip}")
        row = {
            "ip": ip,
            "isp": "",
            "pais": "",
            "ciudad": "",
            "region": "",
            "asn": "",
            "fuente": "https://ipwho.is/",
            "fecha_consulta_utc": timestamp,
            "error": "",
        }
        try:
            response = session.get(f"https://ipwho.is/{ip}", timeout=TIMEOUT)
            response.raise_for_status()
            data = response.json()
            if not data.get("success", True):
                row["error"] = str(data.get("message") or "Consulta no exitosa")
            else:
                connection = data.get("connection") or {}
                row.update({
                    "isp": str(connection.get("isp") or ""),
                    "pais": str(data.get("country") or ""),
                    "ciudad": str(data.get("city") or ""),
                    "region": str(data.get("region") or ""),
                    "asn": str(connection.get("asn") or ""),
                })
        except (requests.RequestException, ValueError) as exc:
            row["error"] = str(exc)

        rows.append(row)
        pause()

    path = RESULTS_DIR / "geolocalizacion.csv"
    fields = [
        "ip", "isp", "pais", "ciudad", "region", "asn",
        "fuente", "fecha_consulta_utc", "error"
    ]
    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n[OK] Geolocalización: {path}")
    print(
        "[i] La ciudad de una IP es aproximada y puede representar al proveedor "
        "o a una red de distribución, no la ubicación física del servidor."
    )

if __name__ == "__main__":
    main()

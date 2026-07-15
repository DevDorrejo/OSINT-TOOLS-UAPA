from __future__ import annotations

import csv
import json
import time
from datetime import datetime, timezone
from urllib.parse import urlparse

import dns.exception
import dns.resolver
import requests

from common import (
    BASE_DIR,
    CONFIG,
    DOMAIN,
    MAX_SUBDOMAINS,
    RESULTS_DIR,
    USER_AGENT,
    is_allowed_host,
    pause,
    read_lines,
)

DNS_TYPES = ("A", "AAAA", "MX", "NS", "TXT", "SOA", "CNAME")

CT_CONNECT_TIMEOUT = int(CONFIG.get("ct_connect_timeout_seconds", 10))
CT_READ_TIMEOUT = int(CONFIG.get("ct_read_timeout_seconds", 90))
CT_RETRIES = max(1, int(CONFIG.get("ct_retries", 3)))


def query_dns(name: str, record_type: str) -> list[str]:
    resolver = dns.resolver.Resolver()
    resolver.timeout = 4
    resolver.lifetime = 10
    try:
        answer = resolver.resolve(name, record_type, search=False)
        return sorted({str(item).strip() for item in answer})
    except (
        dns.resolver.NXDOMAIN,
        dns.resolver.NoAnswer,
        dns.resolver.NoNameservers,
        dns.exception.Timeout,
    ):
        return []


def parse_ct_rows(rows: object) -> list[str]:
    if not isinstance(rows, list):
        raise ValueError("La respuesta de crt.sh no contiene una lista JSON.")

    names: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        for raw_name in str(row.get("name_value", "")).splitlines():
            name = raw_name.strip().lower().lstrip("*.").rstrip(".")
            if (
                (name == DOMAIN or name.endswith("." + DOMAIN))
                and "@" not in name
                and " " not in name
            ):
                names.add(name)
    return sorted(names)


def fetch_ct_names() -> tuple[list[str], str]:
    """
    Consulta crt.sh con reintentos. Un fallo de crt.sh no detiene el trabajo:
    se devuelve una lista vacía y el script continúa con DNS y URLs oficiales.
    """
    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
            "Connection": "close",
        }
    )

    queries = [f"%.{DOMAIN}", DOMAIN]
    errors: list[str] = []

    for query in queries:
        for attempt in range(1, CT_RETRIES + 1):
            try:
                print(
                    f"    intento {attempt}/{CT_RETRIES}, "
                    f"consulta={query!r}, espera máxima={CT_READ_TIMEOUT}s"
                )
                response = session.get(
                    "https://crt.sh/",
                    params={"q": query, "output": "json"},
                    timeout=(CT_CONNECT_TIMEOUT, CT_READ_TIMEOUT),
                )
                response.raise_for_status()

                try:
                    rows = response.json()
                except (json.JSONDecodeError, requests.exceptions.JSONDecodeError) as exc:
                    raise ValueError("crt.sh no devolvió JSON válido.") from exc

                names = parse_ct_rows(rows)
                if names:
                    return names, (
                        f"Consulta exitosa en crt.sh con {len(names)} nombres "
                        f"para {query!r}."
                    )

                errors.append(f"Consulta {query!r}: respuesta válida, sin nombres.")
                break

            except (requests.RequestException, ValueError) as exc:
                message = (
                    f"Consulta {query!r}, intento {attempt}/{CT_RETRIES}: "
                    f"{type(exc).__name__}: {exc}"
                )
                errors.append(message)
                print(f"    [!] {message}")
                if attempt < CT_RETRIES:
                    wait_seconds = min(20, 3 * attempt)
                    print(f"    [i] Reintentando en {wait_seconds} segundos...")
                    time.sleep(wait_seconds)

    status = (
        "No fue posible obtener datos de crt.sh. "
        "El script continuó con el dominio y las URLs oficiales configuradas.\n"
        + "\n".join(errors)
    )
    return [], status


def configured_official_hosts() -> list[str]:
    hosts: set[str] = {DOMAIN, f"www.{DOMAIN}"}

    for filename in ("urls_publicas.txt", "urls_login.txt"):
        for value in read_lines(BASE_DIR / filename):
            try:
                host = (urlparse(value).hostname or "").lower().rstrip(".")
            except ValueError:
                continue
            if is_allowed_host(host):
                hosts.add(host)

    return sorted(hosts)


def resolve_host(name: str) -> tuple[list[str], list[str]]:
    return query_dns(name, "A"), query_dns(name, "AAAA")


def main() -> None:
    timestamp = datetime.now(timezone.utc).isoformat()

    print("[+] Consultando registros DNS públicos del dominio principal...")
    dns_rows: list[dict[str, object]] = []
    for record_type in DNS_TYPES:
        values = query_dns(DOMAIN, record_type)
        if not values:
            dns_rows.append(
                {
                    "dominio": DOMAIN,
                    "tipo": record_type,
                    "valor": "",
                    "fecha_consulta_utc": timestamp,
                    "fuente": "DNS público",
                }
            )
        else:
            for value in values:
                dns_rows.append(
                    {
                        "dominio": DOMAIN,
                        "tipo": record_type,
                        "valor": value,
                        "fecha_consulta_utc": timestamp,
                        "fuente": "DNS público",
                    }
                )

    dns_path = RESULTS_DIR / "dns_records.csv"
    with dns_path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=dns_rows[0].keys())
        writer.writeheader()
        writer.writerows(dns_rows)

    print("[+] Consultando Certificate Transparency en crt.sh...")
    ct_names, ct_status = fetch_ct_names()

    (RESULTS_DIR / "subdominios_crtsh.txt").write_text(
        "\n".join(ct_names) + ("\n" if ct_names else ""),
        encoding="utf-8",
    )
    (RESULTS_DIR / "estado_crtsh.txt").write_text(
        ct_status.strip() + "\n",
        encoding="utf-8",
    )

    configured_names = configured_official_hosts()
    all_names = sorted(set(ct_names) | set(configured_names))

    if not ct_names:
        print("[AVISO] crt.sh no respondió a tiempo o no devolvió datos.")
        print("[i] Se continuará con el dominio y las URLs oficiales configuradas.")

    selected = all_names[:MAX_SUBDOMAINS]
    subdomain_rows: list[dict[str, object]] = []

    for index, name in enumerate(selected, start=1):
        print(f"[{index}/{len(selected)}] Resolviendo {name}")
        ipv4, ipv6 = resolve_host(name)
        addresses = ipv4 + ipv6

        source_parts = []
        if name in ct_names:
            source_parts.append("crt.sh Certificate Transparency")
        if name in configured_names:
            source_parts.append("URL oficial configurada")
        source_parts.append("DNS público")
        source = " y ".join(source_parts)

        if not addresses:
            subdomain_rows.append(
                {
                    "subdominio": name,
                    "ip": "",
                    "tecnologia_identificada": "No evaluada",
                    "fuente": source,
                    "fecha_consulta_utc": timestamp,
                }
            )
        else:
            for address in addresses:
                subdomain_rows.append(
                    {
                        "subdominio": name,
                        "ip": address,
                        "tecnologia_identificada": "No evaluada",
                        "fuente": source,
                        "fecha_consulta_utc": timestamp,
                    }
                )
        pause()

    path = RESULTS_DIR / "subdominios.csv"
    fields = [
        "subdominio",
        "ip",
        "tecnologia_identificada",
        "fuente",
        "fecha_consulta_utc",
    ]
    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(subdomain_rows)

    print(f"\n[OK] DNS: {dns_path}")
    print(f"[OK] Estado de crt.sh: {RESULTS_DIR / 'estado_crtsh.txt'}")
    print(f"[OK] Nombres CT: {RESULTS_DIR / 'subdominios_crtsh.txt'}")
    print(f"[OK] Subdominios resueltos: {path}")

    if len(all_names) > MAX_SUBDOMAINS:
        print(
            f"[i] Se identificaron {len(all_names)} nombres; por seguridad y "
            f"brevedad solo se resolvieron los primeros {MAX_SUBDOMAINS}."
        )


if __name__ == "__main__":
    main()

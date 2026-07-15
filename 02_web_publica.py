from __future__ import annotations

import csv
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from common import (
    BASE_DIR, RESULTS_DIR, TIMEOUT, USER_AGENT,
    is_allowed_host, pause, read_lines, validate_official_url
)

EMAIL_RE = re.compile(
    r"(?<![\w.+-])[\w.+-]+@(?:[\w-]+\.)+[\w-]{2,}(?![\w.-])",
    re.IGNORECASE,
)

def compact(value: str | None) -> str:
    return " ".join((value or "").split())

def main() -> None:
    urls = read_lines(BASE_DIR / "urls_publicas.txt")
    if not urls:
        raise SystemExit("No hay URLs en urls_publicas.txt")

    session = requests.Session()
    session.headers.update({
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml",
    })

    page_rows = []
    email_rows: dict[tuple[str, str], dict[str, str]] = {}
    pdf_urls: set[str] = set()
    timestamp = datetime.now(timezone.utc).isoformat()

    for index, url in enumerate(urls, start=1):
        print(f"[{index}/{len(urls)}] Consultando {url}")
        if not validate_official_url(url):
            print("  [!] Omitida: no pertenece al dominio oficial configurado.")
            continue

        try:
            response = session.get(url, timeout=TIMEOUT, allow_redirects=True)
            final_url = response.url
            if not is_allowed_host(urlparse(final_url).hostname):
                print("  [!] Omitida: la redirección salió del dominio oficial.")
                continue

            content_type = response.headers.get("Content-Type", "")
            body = response.content[:5_000_000]
            text = body.decode(response.encoding or "utf-8", errors="replace")
            soup = BeautifulSoup(text, "html.parser") if "html" in content_type.lower() else None

            title = compact(soup.title.get_text(" ", strip=True) if soup and soup.title else "")
            generator = ""
            if soup:
                tag = soup.find("meta", attrs={"name": re.compile("^generator$", re.I)})
                generator = compact(tag.get("content", "") if tag else "")

            server = compact(response.headers.get("Server"))
            powered_by = compact(response.headers.get("X-Powered-By"))
            technologies = "; ".join(
                part for part in [
                    f"Server: {server}" if server else "",
                    f"X-Powered-By: {powered_by}" if powered_by else "",
                    f"Generator: {generator}" if generator else "",
                ] if part
            ) or "No identificada en encabezados o metadatos HTML"

            page_rows.append({
                "url_solicitada": url,
                "url_final": final_url,
                "estado_http": response.status_code,
                "titulo": title,
                "tecnologia_visible": technologies,
                "tipo_contenido": content_type,
                "fecha_consulta_utc": timestamp,
            })

            candidates = set(EMAIL_RE.findall(text))
            if soup:
                for link in soup.find_all("a", href=True):
                    href = link.get("href", "").strip()
                    absolute = urljoin(final_url, href)
                    parsed = urlparse(absolute)

                    if href.lower().startswith("mailto:"):
                        address = href.split(":", 1)[1].split("?", 1)[0].strip()
                        candidates.update(EMAIL_RE.findall(address))

                    if (
                        is_allowed_host(parsed.hostname)
                        and parsed.path.lower().endswith(".pdf")
                    ):
                        pdf_urls.add(absolute)

            for email in sorted({e.lower() for e in candidates}):
                if email.endswith("@dgii.gov.do"):
                    email_rows[(email, final_url)] = {
                        "correo": email,
                        "nombre_asociado": "",
                        "fuente": final_url,
                        "fecha_consulta_utc": timestamp,
                    }

        except requests.RequestException as exc:
            page_rows.append({
                "url_solicitada": url,
                "url_final": "",
                "estado_http": "",
                "titulo": "",
                "tecnologia_visible": "",
                "tipo_contenido": "",
                "fecha_consulta_utc": timestamp,
                "error": str(exc),
            })
            print(f"  [!] Error: {exc}")

        pause()

    pages_path = RESULTS_DIR / "paginas_publicas.csv"
    page_fields = [
        "url_solicitada", "url_final", "estado_http", "titulo",
        "tecnologia_visible", "tipo_contenido", "fecha_consulta_utc", "error"
    ]
    with pages_path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=page_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(page_rows)

    emails_path = RESULTS_DIR / "correos.csv"
    email_fields = ["correo", "nombre_asociado", "fuente", "fecha_consulta_utc"]
    with emails_path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.DictWriter(fh, fieldnames=email_fields)
        writer.writeheader()
        writer.writerows(sorted(email_rows.values(), key=lambda row: row["correo"]))

    pdf_path = RESULTS_DIR / "pdfs_encontrados.txt"
    pdf_path.write_text(
        "\n".join(sorted(pdf_urls)) + ("\n" if pdf_urls else ""),
        encoding="utf-8",
    )

    print(f"\n[OK] Páginas: {pages_path}")
    print(f"[OK] Correos: {emails_path}")
    print(f"[OK] PDFs encontrados: {pdf_path}")
    print("[i] Revisa los resultados manualmente antes de incluirlos en el informe.")

if __name__ == "__main__":
    main()

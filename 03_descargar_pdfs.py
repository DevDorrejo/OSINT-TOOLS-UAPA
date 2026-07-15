from __future__ import annotations

from pathlib import Path
from urllib.parse import unquote, urlparse

import requests

from common import (
    BASE_DIR, DOCUMENTS_DIR, MAX_DOWNLOAD_BYTES, TIMEOUT,
    USER_AGENT, is_allowed_host, pause, read_lines,
    safe_filename, validate_official_url
)

def main() -> None:
    urls = read_lines(BASE_DIR / "pdfs_seleccionados.txt")
    if not urls:
        raise SystemExit(
            "No hay PDFs seleccionados. Copia pocas URLs oficiales desde "
            "resultados/pdfs_encontrados.txt hacia pdfs_seleccionados.txt."
        )

    session = requests.Session()
    session.headers.update({
        "User-Agent": USER_AGENT,
        "Accept": "application/pdf",
    })

    for index, url in enumerate(urls, start=1):
        print(f"[{index}/{len(urls)}] Descargando {url}")
        if not validate_official_url(url):
            print("  [!] Omitido: URL fuera del dominio oficial.")
            continue

        try:
            with session.get(
                url, timeout=TIMEOUT, stream=True, allow_redirects=True
            ) as response:
                response.raise_for_status()
                if not is_allowed_host(urlparse(response.url).hostname):
                    print("  [!] Omitido: la redirección salió del dominio oficial.")
                    continue

                content_type = response.headers.get("Content-Type", "").lower()
                if "pdf" not in content_type and not response.url.lower().endswith(".pdf"):
                    print(f"  [!] Omitido: no parece PDF ({content_type}).")
                    continue

                raw_name = Path(unquote(urlparse(response.url).path)).name
                filename = safe_filename(raw_name or f"documento_{index}.pdf")
                if not filename.lower().endswith(".pdf"):
                    filename += ".pdf"
                destination = DOCUMENTS_DIR / filename

                downloaded = 0
                with destination.open("wb") as fh:
                    for chunk in response.iter_content(chunk_size=64 * 1024):
                        if not chunk:
                            continue
                        downloaded += len(chunk)
                        if downloaded > MAX_DOWNLOAD_BYTES:
                            fh.close()
                            destination.unlink(missing_ok=True)
                            raise RuntimeError(
                                "El documento supera el límite configurado de descarga."
                            )
                        fh.write(chunk)

                print(f"  [OK] {destination.name} ({downloaded / 1024:.1f} KB)")
        except (requests.RequestException, OSError, RuntimeError) as exc:
            print(f"  [!] Error: {exc}")

        pause()

    print(f"\n[OK] Documentos guardados en: {DOCUMENTS_DIR}")

if __name__ == "__main__":
    main()

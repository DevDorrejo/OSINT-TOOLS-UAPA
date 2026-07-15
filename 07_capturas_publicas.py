from __future__ import annotations

import asyncio
import shutil
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from playwright.async_api import Browser, async_playwright

from common import (
    BASE_DIR,
    SCREENSHOTS_DIR,
    is_allowed_host,
    read_lines,
    safe_filename,
    validate_official_url,
)

SYSTEM_BROWSER_CANDIDATES = (
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
)


def find_system_browser() -> str | None:
    for candidate in SYSTEM_BROWSER_CANDIDATES:
        if Path(candidate).is_file():
            return candidate
    for command in ("chromium", "chromium-browser", "google-chrome"):
        located = shutil.which(command)
        if located:
            return located
    return None


async def launch_browser(playwright) -> Browser:
    try:
        return await playwright.chromium.launch(
            headless=True,
            args=["--disable-dev-shm-usage"],
        )
    except Exception as first_error:
        system_browser = find_system_browser()
        if not system_browser:
            raise RuntimeError(
                "No se pudo iniciar Chromium de Playwright y tampoco se encontró "
                "un navegador Chromium instalado en el sistema. Ejecuta "
                "./instalar_capturas_opensuse.sh."
            ) from first_error

        print(
            "[AVISO] Chromium administrado por Playwright no inició. "
            f"Se usará el navegador del sistema: {system_browser}"
        )
        return await playwright.chromium.launch(
            headless=True,
            executable_path=system_browser,
            args=["--disable-dev-shm-usage"],
        )


async def main() -> None:
    urls = read_lines(BASE_DIR / "urls_login.txt")
    if not urls:
        raise SystemExit("No hay URLs en urls_login.txt")

    async with async_playwright() as playwright:
        browser = await launch_browser(playwright)
        context = await browser.new_context(
            viewport={"width": 1440, "height": 1000},
            locale="es-DO",
            ignore_https_errors=False,
        )
        page = await context.new_page()

        for index, url in enumerate(urls, start=1):
            print(f"[{index}/{len(urls)}] Capturando {url}")
            if not validate_official_url(url):
                print("  [!] Omitida: URL fuera del dominio oficial.")
                continue

            try:
                await page.goto(url, wait_until="domcontentloaded", timeout=45_000)
                await page.wait_for_timeout(3000)

                final_url = page.url
                if not is_allowed_host(urlparse(final_url).hostname):
                    print("  [!] Omitida: la redirección salió del dominio oficial.")
                    continue

                host = urlparse(final_url).hostname or "pagina"
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = safe_filename(f"{host}_{stamp}.png")
                destination = SCREENSHOTS_DIR / filename
                await page.screenshot(path=str(destination), full_page=True)
                print(f"  [OK] {destination.name}")
            except Exception as exc:
                print(f"  [!] Error: {exc}")

        await context.close()
        await browser.close()

    print(
        "\n[i] El script solo abre páginas públicas y toma capturas. "
        "No introduce credenciales ni envía formularios."
    )


if __name__ == "__main__":
    asyncio.run(main())

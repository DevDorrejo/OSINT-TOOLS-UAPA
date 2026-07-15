from __future__ import annotations

import json
import re
import time
from pathlib import Path
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BASE_DIR / "resultados"
DOCUMENTS_DIR = BASE_DIR / "documentos"
SCREENSHOTS_DIR = BASE_DIR / "capturas"
CONFIG_PATH = BASE_DIR / "config.json"

RESULTS_DIR.mkdir(exist_ok=True)
DOCUMENTS_DIR.mkdir(exist_ok=True)
SCREENSHOTS_DIR.mkdir(exist_ok=True)

with CONFIG_PATH.open("r", encoding="utf-8") as fh:
    CONFIG = json.load(fh)

DOMAIN = str(CONFIG["domain"]).strip().lower().rstrip(".")
ORGANIZATION = str(CONFIG["organization"]).strip()
TIMEOUT = int(CONFIG.get("timeout_seconds", 25))
DELAY = float(CONFIG.get("request_delay_seconds", 2))
MAX_DOWNLOAD_BYTES = int(CONFIG.get("max_download_mb", 30)) * 1024 * 1024
MAX_SUBDOMAINS = int(CONFIG.get("max_subdomains_to_resolve", 100))

USER_AGENT = (
    "GrupoAD-OSINT-Pasivo/1.0 "
    "(actividad academica; consultas publicas; sin autenticacion ni escaneo)"
)

def is_allowed_host(hostname: str | None) -> bool:
    if not hostname:
        return False
    host = hostname.lower().rstrip(".")
    return host == DOMAIN or host.endswith("." + DOMAIN)

def validate_official_url(url: str) -> bool:
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return False
    return parsed.scheme in {"http", "https"} and is_allowed_host(parsed.hostname)

def read_lines(path: Path) -> list[str]:
    if not path.exists():
        return []
    values = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        value = raw.strip()
        if value and not value.startswith("#"):
            values.append(value)
    return values

def safe_filename(value: str, default: str = "archivo") -> str:
    value = re.sub(r"[^\w.\-]+", "_", value, flags=re.UNICODE).strip("._")
    return value[:180] or default

def pause() -> None:
    time.sleep(max(0.0, DELAY))

#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [[ ! -x .venv/bin/python ]]; then
  printf '[ERROR] Ejecuta primero: ./instalar_opensuse.sh\n' >&2
  exit 1
fi

# shellcheck disable=SC1091
source .venv/bin/activate

printf '[INFO] Instalando Playwright dentro del entorno virtual...\n'
python -m pip install -r requirements_capturas.txt

printf '[INFO] Descargando Chromium administrado por Playwright...\n'
if python -m playwright install chromium; then
  printf '\n[OK] Capturas habilitadas. Ejecuta: ./tomar_capturas.sh\n'
else
  printf '\n[AVISO] Playwright no pudo descargar o preparar Chromium.\n' >&2
  printf '%s\n' \
    'El script de capturas también intenta usar un navegador del sistema en:' \
    '  /usr/bin/chromium' \
    '  /usr/bin/chromium-browser' \
    '  /usr/bin/google-chrome' \
    'Instala uno disponible para tu versión de openSUSE y vuelve a ejecutar ./tomar_capturas.sh.' >&2
  exit 1
fi

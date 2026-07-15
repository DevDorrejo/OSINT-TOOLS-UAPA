#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [[ ! -x .venv/bin/python ]]; then
  printf '[ERROR] Ejecuta primero: ./instalar_opensuse.sh\n' >&2
  exit 1
fi

PYTHON="$SCRIPT_DIR/.venv/bin/python"

printf '[1/2] Descargando únicamente los PDF seleccionados...\n'
"$PYTHON" 03_descargar_pdfs.py
printf '\n[2/2] Extrayendo metadatos locales...\n'
"$PYTHON" 04_metadatos_pdf.py
printf '\n[OK] Revisa resultados/metadatos.csv\n'

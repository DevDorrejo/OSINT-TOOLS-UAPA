#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [[ ! -x .venv/bin/python ]]; then
  printf '[ERROR] Ejecuta primero: ./instalar_opensuse.sh\n' >&2
  exit 1
fi

"$SCRIPT_DIR/.venv/bin/python" 07_capturas_publicas.py

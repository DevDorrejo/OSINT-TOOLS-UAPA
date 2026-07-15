#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

log() { printf '\n[%s] %s\n' "$1" "$2"; }
fail() { printf '\n[ERROR] %s\n' "$1" >&2; exit 1; }

if ! command -v zypper >/dev/null 2>&1; then
  fail "Este instalador está preparado para openSUSE y no encontró zypper."
fi

log INFO "Comprobando Python 3 y herramientas de entorno virtual..."

packages=()
command -v python3 >/dev/null 2>&1 || packages+=(python3)
python3 -m pip --version >/dev/null 2>&1 || packages+=(python3-pip)

if ((${#packages[@]} > 0)); then
  log INFO "Se instalarán paquetes del sistema: ${packages[*]}"
  sudo zypper --non-interactive install "${packages[@]}"
fi

command -v python3 >/dev/null 2>&1 || fail "No fue posible instalar o localizar python3."

if [[ ! -d .venv ]]; then
  log INFO "Creando el entorno virtual .venv..."
  if ! python3 -m venv .venv; then
    log AVISO "python3 -m venv no está disponible. Intentando con python3-virtualenv..."
    sudo zypper --non-interactive install python3-virtualenv
    python3 -m virtualenv .venv
  fi
else
  log INFO "El entorno virtual .venv ya existe."
fi

# shellcheck disable=SC1091
source .venv/bin/activate

log INFO "Actualizando pip dentro del entorno virtual..."
python -m pip install --upgrade pip

log INFO "Instalando dependencias principales..."
python -m pip install -r requirements.txt

log OK "Instalación principal completada."
printf '%s\n' \
  "Para ejecutar la recolección base:" \
  "  ./ejecutar_base.sh" \
  "" \
  "Para habilitar las capturas públicas:" \
  "  ./instalar_capturas_opensuse.sh"

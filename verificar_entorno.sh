#!/usr/bin/env bash
set -u

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

status=0
check_cmd() {
  local command_name="$1"
  if command -v "$command_name" >/dev/null 2>&1; then
    printf '[OK] %-15s %s\n' "$command_name" "$(command -v "$command_name")"
  else
    printf '[FALTA] %s\n' "$command_name"
    status=1
  fi
}

printf '=== Verificación del entorno openSUSE ===\n'
if [[ -r /etc/os-release ]]; then
  . /etc/os-release
  printf 'Sistema: %s\n' "${PRETTY_NAME:-desconocido}"
fi

check_cmd zypper
check_cmd python3
check_cmd curl

if [[ -x .venv/bin/python ]]; then
  printf '[OK] Entorno virtual: %s\n' "$SCRIPT_DIR/.venv"
  .venv/bin/python --version
  .venv/bin/python -m pip --version
  .venv/bin/python - <<'PY'
modules = ["requests", "dns", "bs4", "pypdf"]
for module in modules:
    try:
        __import__(module)
        print(f"[OK] módulo Python: {module}")
    except Exception as exc:
        print(f"[FALTA] módulo Python: {module} ({exc})")
PY
else
  printf '[FALTA] Entorno virtual .venv. Ejecuta ./instalar_opensuse.sh\n'
  status=1
fi

exit "$status"

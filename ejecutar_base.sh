#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [[ ! -x .venv/bin/python ]]; then
  printf '[ERROR] No existe el entorno virtual. Ejecuta primero: ./instalar_opensuse.sh\n' >&2
  exit 1
fi

PYTHON="$SCRIPT_DIR/.venv/bin/python"
FAILURES=0

run_step() {
  local number="$1"
  local title="$2"
  local script="$3"

  printf '\n[%s] %s\n' "$number" "$title"
  if "$PYTHON" "$script"; then
    printf '[OK] Paso completado: %s\n' "$title"
  else
    printf '[AVISO] El paso presentó un error y se continuará con los demás: %s\n' "$title" >&2
    FAILURES=$((FAILURES + 1))
  fi
}

printf '=== Kit OSINT pasivo DGII para openSUSE ===\n'
printf 'Directorio: %s\n' "$SCRIPT_DIR"

run_step '1/4' 'DNS, MX, Certificate Transparency, subdominios e IP' '01_dns_ct.py'
run_step '2/4' 'Páginas públicas, tecnologías visibles, correos y PDF enlazados' '02_web_publica.py'
run_step '3/4' 'Geolocalización aproximada de IP públicas' '05_geolocalizacion.py'
run_step '4/4' 'Diccionario institucional básico' '06_diccionario.py'

printf '\n[OK] Ejecución terminada. Revisa: %s/resultados\n' "$SCRIPT_DIR"
if (( FAILURES > 0 )); then
  printf '[AVISO] Hubo %s paso(s) con errores. Revisa los mensajes y los archivos generados.\n' "$FAILURES" >&2
fi

printf '%s\n' \
  'Para continuar con los metadatos:' \
  '  1. Revisa resultados/pdfs_encontrados.txt.' \
  '  2. Copia pocas URLs oficiales a pdfs_seleccionados.txt.' \
  '  3. Ejecuta ./procesar_pdfs.sh.'

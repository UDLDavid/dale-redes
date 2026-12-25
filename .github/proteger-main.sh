#!/bin/sh
# Aplica el ruleset `proteger-main` a la rama por defecto (crea o actualiza, idempotente).
#   sh .github/proteger-main.sh [--con-ci | --sin-ci] [--desactivar]
# Sin opciones conserva si el CI se exige. `--cuerpo <nuevo|con-ci|sin-ci>` imprime el JSON
# que enviaría, sin red (para las pruebas).
set -eu

aqui=$(dirname "$0")
nombre=proteger-main
ci=igual
enforcement=active
solo_cuerpo=0
actual=

while [ $# -gt 0 ]; do
  case "$1" in
    --con-ci) [ "$ci" = no ] && { echo "--con-ci y --sin-ci son incompatibles" >&2; exit 2; }; ci=si ;;
    --sin-ci) [ "$ci" = si ] && { echo "--con-ci y --sin-ci son incompatibles" >&2; exit 2; }; ci=no ;;
    --desactivar) enforcement=disabled ;;
    --cuerpo)
      [ $# -ge 2 ] || { echo "--cuerpo necesita nuevo, con-ci o sin-ci" >&2; exit 2; }
      solo_cuerpo=1; actual=$2; shift ;;
    *) echo "opción desconocida: $1" >&2; exit 2 ;;
  esac
  shift
done

construir_cuerpo() { # <actual> <ci_pedido> <enforcement>
  case "$1" in
    nuevo | con-ci | sin-ci) ;;
    *) echo "estado actual desconocido: $1" >&2; return 2 ;;
  esac
  con=$2
  if [ "$con" = igual ]; then
    if [ "$1" = con-ci ]; then con=si; else con=no; fi
  fi
  if [ "$con" = si ]; then
    jq --arg e "$3" --slurpfile ci "$aqui/proteger-main-ci.json" \
      '.enforcement = $e | .rules += $ci' "$aqui/proteger-main.json"
  else
    jq --arg e "$3" '.enforcement = $e' "$aqui/proteger-main.json"
  fi
}

if [ "$solo_cuerpo" = 1 ]; then
  cuerpo=$(construir_cuerpo "$actual" "$ci" "$enforcement") || exit 2
  printf '%s\n' "$cuerpo"
  exit 0
fi

repo=$(gh repo view --json nameWithOwner -q .nameWithOwner)
id=$(gh api "repos/$repo/rulesets" | jq -r --arg n "$nombre" '.[] | select(.name == $n) | .id' | head -n 1)

if [ -z "$id" ]; then
  actual=nuevo
else
  actual=$(gh api "repos/$repo/rulesets/$id" |
    jq -r 'if any(.rules[]; .type == "required_status_checks") then "con-ci" else "sin-ci" end')
fi

cuerpo=$(construir_cuerpo "$actual" "$ci" "$enforcement") || exit 2
if [ -z "$id" ]; then
  printf '%s' "$cuerpo" | gh api -X POST "repos/$repo/rulesets" --input - > /dev/null
else
  printf '%s' "$cuerpo" | gh api -X PUT "repos/$repo/rulesets/$id" --input - > /dev/null
fi

if printf '%s' "$cuerpo" | jq -e 'any(.rules[]; .type == "required_status_checks")' > /dev/null; then
  texto_ci="CI exigido"
else
  texto_ci="CI no exigido"
fi

echo "ruleset $nombre en $repo: $enforcement"
tipos=$(gh api "repos/$repo/rules/branches/main" | jq -r '[.[].type] | unique | join(", ")')
echo "reglas que GitHub aplica a main: ${tipos:-ninguna}"
if [ "$enforcement" = disabled ]; then
  echo "ruleset desactivado, $texto_ci"
else
  n=$(gh api "repos/$repo/rules/branches/main" | jq 'map(.type) | unique | length')
  echo "$n reglas activas en main, $texto_ci"
fi

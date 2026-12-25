#!/bin/sh
# Comprueba la protección de main contra GitHub (necesita red y el token de gh).
#   sh tests/comprobar_proteccion.sh [--con-ci] [--en-vivo]
# Lectura siempre; con --en-vivo intenta empujes prohibidos con commits vacíos, sin forzar
# nunca para restaurar. Sale 0 si todo se cumple, 1 si falta algo, 2 por opción desconocida.
set -eu

con_ci=0
en_vivo=0
for a in "$@"; do
  case "$a" in
    --con-ci) con_ci=1 ;;
    --en-vivo) en_vivo=1 ;;
    *) echo "opción desconocida: $a" >&2; exit 2 ;;
  esac
done

faltan=""
repo=$(gh repo view --json nameWithOwner -q .nameWithOwner)
activas=$(gh api "repos/$repo/rules/branches/main" | jq -r '.[].type' 2> /dev/null || true)
for t in deletion non_fast_forward pull_request; do
  printf '%s\n' "$activas" | grep -qx "$t" || faltan="$faltan regla:$t"
done

id=$(gh api "repos/$repo/rulesets" | jq -r '.[] | select(.name == "proteger-main") | .id' 2> /dev/null | head -n 1 || true)
ci_exigido=0
if [ -z "$id" ]; then
  faltan="$faltan ruleset:proteger-main"
else
  rs=$(gh api "repos/$repo/rulesets/$id")
  [ "$(printf '%s' "$rs" | jq -r .enforcement)" = active ] || faltan="$faltan enforcement:active"
  [ "$(printf '%s' "$rs" | jq -c .bypass_actors)" = "[]" ] || faltan="$faltan bypass_actors:vacío"
  if printf '%s' "$rs" | jq -e '[.rules[] | select(.type == "required_status_checks")
      | .parameters.required_status_checks[].context] | contains(["pruebas", "docker"])' > /dev/null 2>&1; then
    ci_exigido=1
  fi
fi
if [ "$con_ci" = 1 ] && [ "$ci_exigido" = 0 ]; then
  faltan="$faltan required_status_checks(pruebas,docker)"
fi

if [ -n "$faltan" ]; then
  echo "falta:$faltan"
  echo "no se ha empujado nada"
  exit 1
fi
if [ "$ci_exigido" = 1 ]; then echo "CI exigido"; else echo "CI no exigido"; fi
echo "lectura correcta: deletion, non_fast_forward y pull_request activas en main"
[ "$en_vivo" = 1 ] || exit 0

msg_pr="Changes must be made through a pull request"
msg_ff="Cannot force-push to this branch"
git fetch origin main
base=$(git rev-parse origin/main)
arbol=$(git rev-parse "$base^{tree}")
padre=$(git rev-parse "$base~1")
rechazados=0
nombrados=0

# 1. Push directo
c1=$(git commit-tree "$arbol" -p "$base" -m "prueba de protección de main (#22): debe rechazarse")
if salida=$(git push origin "$c1:refs/heads/main" 2>&1); then
  echo "$salida"
  echo "ACEPTADO el push directo: $c1. La protección no funciona; el commit está vacío y no se deshace."
  exit 1
fi
echo "$salida"
rechazados=$((rechazados + 1))
case "$salida" in *"$msg_pr"*) nombrados=$((nombrados + 1)) ;; esac

# 2. Push forzado
c2=$(git commit-tree "$arbol" -p "$padre" -m "prueba de protección de main (#22): debe rechazarse")
if salida=$(git push --force origin "$c2:refs/heads/main" 2>&1); then
  echo "$salida"
  echo "ACEPTADO el push forzado: main era $base y ahora es $c2"
  c3=$(git commit-tree "$arbol" -p "$c2" -p "$base" -m "restaurar main tras la prueba de protección (#22)")
  if ! git push origin "$c3:refs/heads/main"; then
    echo "No se pudo restaurar sin forzar. main original: $base; main actual: $c2."
    echo "Pasos: sh .github/proteger-main.sh --desactivar; reparar main; sh .github/proteger-main.sh"
  fi
  exit 1
fi
echo "$salida"
rechazados=$((rechazados + 1))
case "$salida" in *"$msg_ff"*) nombrados=$((nombrados + 1)) ;; esac

# 3. Borrado
if salida=$(git push origin ":refs/heads/main" 2>&1); then
  echo "$salida"
  echo "ACEPTADO el borrado de main; se vuelve a crear sin forzar."
  git push origin "$base:refs/heads/main"
  exit 1
fi
echo "$salida"
rechazados=$((rechazados + 1))

echo "$rechazados de 3 empujes rechazados, $nombrados con la regla nombrada"
[ "$rechazados" -ge 3 ] && [ "$nombrados" -ge 2 ]

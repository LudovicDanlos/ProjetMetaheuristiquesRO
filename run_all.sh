#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

sortie="${1:-lab/resultats_tous.csv}"
mkdir -p "$(dirname "$sortie")"
temp="$(mktemp)"
trap 'rm -f "$temp"' EXIT

shopt -s nullglob
instances=(data/*.dat)
if ((${#instances[@]} == 0)); then
  echo "Aucune instance .dat trouvée dans data/" >&2
  exit 1
fi

for i in "${!instances[@]}"; do
  instance="$(basename "${instances[$i]}")"
  python3 -m lab.run_tests \
    --mode algorithmes \
    --instance "$instance" \
    --sortie "$temp"

  if ((i == 0)); then
    cp "$temp" "$sortie"
  else
    tail -n +2 "$temp" >> "$sortie"
  fi
done

echo "Résultats enregistrés dans $sortie"
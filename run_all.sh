#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

sortie="${1:-lab/resultats_tous.csv}"
sortie_dir="$(dirname "$sortie")"
sortie_nom="$(basename "$sortie")"
mkdir -p "$sortie_dir"
temp="$(mktemp)"
trap 'rm -f "$temp"' EXIT

shopt -s nullglob
instances=(data/*.dat)
if ((${#instances[@]} == 0)); then
  echo "Aucune instance .dat trouvée dans data/" >&2
  exit 1
fi

for m in 1 2 3; do
  if [[ "$sortie_nom" == *.* ]]; then
    sortie_m="$sortie_dir/${sortie_nom%.*}_m${m}.${sortie_nom##*.}"
  else
    sortie_m="$sortie_dir/${sortie_nom}_m${m}.csv"
  fi
  echo "Campagne avec m=$m"

  for i in "${!instances[@]}"; do
    instance="$(basename "${instances[$i]}")"
    # lab.run_tests ajoute à la fin du fichier : on vide le fichier temporaire
    # pour ne pas recopier les résultats des instances précédentes.
    : > "$temp"
    python3 -m lab.run_tests \
      --mode algorithmes \
      --instance "$instance" \
      --nb-pistes "$m" \
      --sortie "$temp"

    if ((i == 0)); then
      cp "$temp" "$sortie_m"
    else
      tail -n +2 "$temp" >> "$sortie_m"
    fi
  done
done

echo "Résultats enregistrés dans :"
for m in 1 2 3; do
  if [[ "$sortie_nom" == *.* ]]; then
    echo "  $sortie_dir/${sortie_nom%.*}_m${m}.${sortie_nom##*.}"
  else
    echo "  $sortie_dir/${sortie_nom}_m${m}.csv"
  fi
done

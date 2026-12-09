#!/usr/bin/env bash
# SPDX-License-Identifier: CERN-OHL-S-2.0
# Tranche le palier ou l'eprouvette pour la FLSun QQ-S, puis controle et dessine les supports.
#
#   ./trancher.sh palier       -> gcodes/palier_gauche_pla_pied.gcode
#   ./trancher.sh eprouvette   -> gcodes/eprouvette_lego_pla.gcode (sans support)
#
# Palier : pied sur le plateau, supports arborescents, ponts soutenus (le profil a
# dont_support_bridges = 1, qui laissait le toit du caisson sans support). Le G-code
# va dans le dossier d'impression de Klipper ; RIEN n'est lance : je valide d'abord
# le trancage (visionneuse PrusaSlicer + vues des supports), voir CONSTRUCTION.md.
set -euo pipefail
ici="$(cd "$(dirname "$0")" && pwd)"
piece="$(dirname "$ici")"
# FLSUN : dossier de PrusaSlicer (AppImage extraite, squashfs-root) et des profils de tranchage
flsun="${FLSUN:-$HOME/dev/perso/flsun}"
base=(--export-gcode --load "$flsun/slicer/qqs-pla-prod.ini" --layer-height 0.28 --perimeters 2
      --fill-density 15% --gcode-label-objects firmware)
case "${1:-}" in
  palier)
    blender --background --python "$piece/palier.py" | sed -n '/=== palier/,$p'
    sortie="$flsun/gcodes/palier_gauche_pla_pied.gcode"
    (cd "$flsun" && env -u WAYLAND_DISPLAY ./squashfs-root/AppRun "${base[@]}" --support-material \
        --support-material-threshold 40 --support-material-style organic --no-dont-support-bridges \
        "$piece/palier-gauche.stl" --output "$sortie")
    grep -m1 'estimated printing time (normal' "$sortie"
    blender --background --python "$ici/controle_surplombs.py" -- pied "$sortie" 2>&1 | grep -E '\| surplombs|^    '
    blender --background --python "$ici/controle_trous_tenons.py" -- pied "$sortie" 2>&1 | grep -E '\| points|^    '
    "$flsun/cad-env/bin/python" "$ici/vues_supports.py" "$sortie" "$piece/rendus/supports-palier.png"
    echo "a controler avant impression :$flsun/squashfs-root/AppRun --gcodeviewer $sortie et $piece/rendus/supports-palier.png"
    ;;
  eprouvette)
    blender --background --python "$piece/eprouvette.py" | grep -E '^(eprouvette|trous|tenons)'
    sortie="$flsun/gcodes/eprouvette_lego_pla.gcode"
    (cd "$flsun" && env -u WAYLAND_DISPLAY ./squashfs-root/AppRun "${base[@]}" "$piece/eprouvette.stl" --output "$sortie")
    grep -m1 'estimated printing time (normal' "$sortie"
    ;;
  *) echo "usage : $0 palier|eprouvette" >&2; exit 1 ;;
esac

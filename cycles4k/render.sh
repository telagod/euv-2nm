#!/usr/bin/env bash
# Render one complete set of native plates, including the reveal and two simultaneous instruments.
# Usage: BLENDER=/path/to/blender DEVICE=OPTIX bash render.sh draft|full /absolute/scratch/plates
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
mode="$1"
mkdir -p "$2"
out="$(cd "$2" && pwd)"
render(){
    local src="$1" dest="$2" range="$3" width="$4"
    shift 4
    local cap=()
    if [[ $mode == draft ]]; then width=768; cap=(--samples 3); fi
    echo "$(date -u) $src $dest $range $width"
    mkdir -p "$out/$dest"
    "${BLENDER:-blender}" -b --factory-startup -t 4 --python-exit-code 1 "$root/reels/$src.blend" \
        -P "$root/src/trace.py" -- "$out/$dest" "$range" --width "$width" "${cap[@]}" "$@" 2>&1 | \
        grep --line-buffered -E 'CYCLES|^REC |^Saved:|^Time:|^Error|^Warning|^Traceback|^  File|^Assertion|[a-z]Error:|^Blender|^Read blend' > "$out/$dest/log"
}
[[ $mode == draft || $mode == full ]]
render Machine Machine 1-1632,1849-3456 3840
render Machine Shell 193-257 3840 --closed
render Machine Valve 751-843 1152 --camera 'LL • butterfly'
render Machine Reticle 2113-2280 1664 --camera 'RS • synchronized insert'
render Tin Tin 1-312 3840
render Plasma Plasma 1-480 3840
render Field Field 1-240 3840
render Mask Mask 1-144 3840
render Focus Focus 1-120 3840
render Resist Resist 1-360 3840
render Interior Interior 1-648 3840

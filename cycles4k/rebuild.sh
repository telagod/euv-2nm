#!/usr/bin/env bash
# Work in a fresh copy. "all" derives every native reel from source, then reopens them.
set -euo pipefail
cd "$(dirname "$0")"
mode="${1:-all}"
[[ $mode == all || $mode == build || $mode == verify ]]
root="$PWD"
work="$root/.rebuild"
mkdir -p "$work/cache" "$work/user" "$work/tables"
export TMPDIR="$work" XDG_CACHE_HOME="$work/cache" BLENDER_USER_CONFIG="$work/user"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
blender_bin="$(command -v "${BLENDER:-blender}")"
native() {
    echo "$(date -u) $*"
    PATH=/usr/bin:/bin "$blender_bin" -b --factory-startup -t 4 --python-exit-code 1 "$@"
}
if [[ $mode != verify ]]; then
    native -P models/assembly/src/build.py
    native models/assembly/NXE3800E.blend -P models/assembly/src/check.py
    native -P models/assembly/src/source_study.py
    mv models/assembly/NXE3800E.blend base.blend
    mv models/assembly/checks.json base.json
    for name in tin wafer reticle resist; do
        native -P "models/slowmotion/src/$name.py"
    done
    mv models/slowmotion/0[1234]-*.blend models/
    native models/01-Tin.blend -P models/plasma4k/src/seed.py
    (
        cd models/plasma4k
        python3 src/atom.py "$work/tables"
        g++ -O3 -march=native -std=c++17 -Wall -Wextra src/solver.cpp -o "$work/solver"
        g++ -O3 -march=native -std=c++17 -Wall -Wextra src/sod.cpp -o "$work/sod"
        "$work/sod" "$work"
        "$work/solver" "$work/tables" "$work/hydro" 5 .125 .30 980 1 1 > "$work/hydro.log"
        cp "$work/hydro.csv" energy.csv
        python3 src/radiation.py "$work"
        python3 src/bow.py "$work"
        python3 src/diagnostics.py "$work"
        native -P src/stage.py -- "$work/Target.blend"
        native "$work/Target.blend" -P src/volume.py -- "$work"
        mv Plasma.blend ../
        # The sensitivity calculations use the same initial state and pulse.
        for case_spec in 'dx7 7.5 .30 1 1' 'dx3 3.75 .30 1 1' 'abs24 5 .24 1 1' 'abs36 5 .36 1 1' \
                         'ion50 5 .30 .5 1' 'ion200 5 .30 2 1' 'cool50 5 .30 1 .5' 'cool200 5 .30 1 2'; do
            read -r label dx eta ion cool <<< "$case_spec"
            echo "$(date -u) $label"
            "$work/solver" "$work/tables" "$work/$label" "$dx" 1 "$eta" 980 "$ion" "$cool" > "$work/$label.log"
        done
        python3 src/audit.py "$work"
    )
    native -P src/build.py
    native -P src/conform.py
    native reels/Machine.blend -P src/interior.py -- reels/Interior.blend
    native -P src/micro.py
    native -P src/plasma_reel.py -- "$work"
    native -P src/metrology.py -- Focus
    native -P src/metrology.py -- Resist
    native reels/Machine.blend -P src/telemetry.py
fi
if [[ $mode != build ]]; then
    for label in verify detail_checks clearance hardware_checks meter; do
        native Scanner.blend -P "src/$label.py"
    done
    native -P src/cone.py -- "$root/cone.json"
    for label in landing front; do
        native reels/Machine.blend -P "src/$label.py" -- "$root/$label.json"
    done
    native reels/Machine.blend -P src/interfaces.py
    native reels/Machine.blend -P src/vessel.py
    native reels/Machine.blend -P src/fixed_check.py
    native -P src/interior_check.py
    native -P src/near.py
    native -P models/slowmotion/src/verify.py -- "$root/microscope.json"
    native reels/Plasma.blend -P models/plasma4k/src/reopen.py -- "$root/volume.json"
fi
echo "$(date -u) Completed $mode"

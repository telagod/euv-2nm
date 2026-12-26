#!/usr/bin/env bash
# Encode a previously rendered set of Cycles plates. Use "check" to only reopen the film and verify the originals.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
work="$PWD/.playback"
mkdir -p "$work/cache" "$work/user"
export TMPDIR="$work" XDG_CACHE_HOME="$work/cache" BLENDER_USER_CONFIG="$work/user"
blender_bin="$(command -v "${BLENDER:-blender}")"
native() {
    PATH=/usr/bin:/bin "$blender_bin" -b --factory-startup -t 4 --python-exit-code 1 "$@"
}
if [[ "$1" != check ]]; then
    python3 src/compose.py "$1" NXE-Cycles-4K.mp4
    python3 src/compose.py --interior "$1" Interior-4K.mp4
    python3 src/proof.py "$1"
    python3 src/quality.py
    python3 src/extract.py
    python3 src/inspect_video.py
    # Derive the lighter mobile copy from the verified UHD master.
    ffmpeg -v error -nostdin -xerror -y -threads 4 -i NXE-Cycles-4K.mp4 -map 0:v:0 -map_chapters 0 -an \
        -filter_threads 2 -vf scale=1280:720:flags=lanczos -pix_fmt yuv420p -c:v libx264 -preset fast \
        -threads 4 -crf 19 -g 48 -force_key_frames chapters -movflags +faststart \
        -metadata 'title=W17 · 一片晶圆的曝光之旅  /  720p' preview/Watch.mp4
    python3 src/viewer.py
    native -P src/timeline.py -- NXE-Cycles-4K.mp4 Timeline.blend
    # Optional saved GUI layout for an isolated Linux build.
    if [[ ${2:-} == fit ]]; then
        for project in reels/Machine.blend reels/Interior.blend Timeline.blend; do
            tmp=$(mktemp "$PWD/$(dirname "$project")/.layout-XXXXXXXX.blend")
            trap 'rm -f -- "$tmp"' EXIT
            PATH=/usr/bin:/bin LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=2 \
                xvfb-run -a -s '-screen 0 1600x960x24 -nolisten tcp' "$blender_bin" \
                --factory-startup --disable-autoexec -noaudio -p 10 10 1550 920 -t 4 --python-exit-code 1 \
                "$project" -P src/workspace.py -- "$tmp"
            test -s "$tmp"
            mv "$tmp" "$project"
            trap - EXIT
        done
    fi
else
    python3 src/proof.py
fi
native Timeline.blend -P src/reopen.py -- "$work"
python3 src/playback.py "$work"
if [[ "$1" != check ]]; then
    cp "$work/reopen.json" "$work/playback.json" .
fi

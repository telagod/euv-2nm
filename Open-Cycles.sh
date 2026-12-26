#!/usr/bin/env bash
# 优先使用项目自带的 Blender，其次使用 BLENDER 指定的路径或 PATH 中的 Blender。
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-Timeline}" in
    Timeline) scene=Timeline ;;
    Machine|Interior) scene="reels/$1" ;;
    *) echo '用法  bash Open-Cycles.sh [Timeline|Machine|Interior]' >&2; exit 2 ;;
esac
if [[ ! -f "$PWD/cycles4k/$scene.blend" ]]; then
    echo '请从 https://github.com/telagod/euv-2nm/releases/latest 下载完整工程包并解压。' >&2
    exit 1
fi
binary="$PWD/.cy/blender/blender"
if [[ ! -x "$binary" ]]; then
    binary="$(command -v "${BLENDER:-blender}")" || {
        echo '请安装 Blender 4.2 LTS，并将 BLENDER 设为可执行文件路径。' >&2
        exit 1
    }
fi
localdir="$PWD/.cy/desktop"
export BLENDER_USER_CONFIG="$localdir/config" BLENDER_USER_SCRIPTS="$localdir/scripts" XDG_CACHE_HOME="$localdir/cache"
export TMPDIR="$localdir/tmp" CUDA_CACHE_PATH="$localdir/cuda" OPTIX_CACHE_PATH="$localdir/optix"
mkdir -p "$BLENDER_USER_CONFIG" "$BLENDER_USER_SCRIPTS" "$XDG_CACHE_HOME" "$TMPDIR" "$CUDA_CACHE_PATH" "$OPTIX_CACHE_PATH"
exec "$binary" --disable-autoexec "$PWD/cycles4k/$scene.blend"

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ -n "${TERMUX_VERSION:-}" ] || [[ "${PREFIX:-}" == *com.termux* ]]; then
  pkg install -y python ffmpeg nodejs
  echo "Instala Deno si esta disponible en tu repositorio: pkg install deno"
elif [[ "$(uname)" == Darwin ]]; then
  command -v brew >/dev/null || { echo "Se requiere Homebrew: https://brew.sh"; exit 1; }
  brew install python ffmpeg deno
elif command -v apt-get >/dev/null; then
  sudo apt-get update
  sudo apt-get install -y python3 python3-venv python3-tk ffmpeg nodejs
else
  echo "Instala Python 3, FFmpeg, FFprobe y Deno o Node.js usando tu gestor."
fi
python3 -m venv .venv
.venv/bin/python -m pip install -U 'yt-dlp[default]'
echo "Ejecuta: ./musicamo.sh --cli"

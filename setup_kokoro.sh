#!/usr/bin/env bash
# Sets up the free local engine: Kokoro in a private venv plus the models.
set -euo pipefail

SKILL_DIR="$HOME/.agents/skills/elvis"
MODELS_DIR="$SKILL_DIR/models"
VENV_DIR="$SKILL_DIR/.venv-kokoro"

while [ $# -gt 0 ]; do
  case "$1" in
    --dir) SKILL_DIR="$2"; shift 2 ;;
    *) echo "Uso: bash setup_kokoro.sh [--dir /caminho/da/skill]"; exit 1 ;;
  esac
done

MODELS_DIR="$SKILL_DIR/models"
VENV_DIR="$SKILL_DIR/.venv-kokoro"
mkdir -p "$MODELS_DIR"

if ! command -v uv >/dev/null 2>&1; then
  echo "Erro: o uv não está instalado."
  echo "Instale com: curl -LsSf https://astral.sh/uv/install.sh | sh"
  exit 1
fi

echo "1/3 Criando o ambiente Python 3.12."
uv venv --python 3.12 "$VENV_DIR"

echo "2/3 Instalando kokoro-onnx, soundfile e numpy."
uv pip install --python "$VENV_DIR/bin/python" \
  kokoro-onnx==0.6.1 soundfile numpy

echo "3/3 Baixando os modelos (cerca de 337 MB, só na primeira vez)."
MODEL="$MODELS_DIR/kokoro-v1.0.onnx"
VOICES="$MODELS_DIR/voices-v1.0.bin"
BASE_URL="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"

if [ ! -f "$MODEL" ]; then
  curl -L --fail --progress-bar -o "$MODEL.part" "$BASE_URL/kokoro-v1.0.onnx"
  mv "$MODEL.part" "$MODEL"
else
  echo "Modelo já existe, pulando."
fi

if [ ! -f "$VOICES" ]; then
  curl -L --fail --progress-bar -o "$VOICES.part" "$BASE_URL/voices-v1.0.bin"
  mv "$VOICES.part" "$VOICES"
else
  echo "Vozes já existem, pulando."
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo
  echo "Atenção: o ffmpeg não está instalado. Ele é necessário para converter o wav em mp3."
  echo "macOS: brew install ffmpeg"
  echo "Linux: sudo apt install ffmpeg"
fi

echo
echo "Kokoro pronto. Teste com:"
echo "  python3 $SKILL_DIR/tts.py --engine kokoro --voice teacher --text \"Hello class.\" --out test.mp3"

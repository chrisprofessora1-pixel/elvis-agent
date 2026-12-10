#!/usr/bin/env bash
# Installs the Elvis agent and skill for OpenCode on macOS and Linux.
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WITH_KOKORO=1

while [ $# -gt 0 ]; do
  case "$1" in
    --no-kokoro) WITH_KOKORO=0; shift ;;
    *) echo "Uso: bash install.sh [--no-kokoro]"; exit 1 ;;
  esac
done

CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/opencode"
AGENT_DIR="$CONFIG_DIR/agents"
SKILL_DIR="$HOME/.agents/skills/elvis"

mkdir -p "$AGENT_DIR"
mkdir -p "$SKILL_DIR"

echo "1/4 Instalando o agente."
if [ -f "$AGENT_DIR/elvis.md" ]; then
  BACKUP="$AGENT_DIR/elvis.md.bak.$(date +%Y%m%d%H%M%S)"
  cp "$AGENT_DIR/elvis.md" "$BACKUP"
  echo "Versão anterior guardada em: $BACKUP"
fi
cp "$REPO_DIR/opencode/agents/elvis.md" "$AGENT_DIR/elvis.md"

echo "2/4 Instalando a skill."
cp "$REPO_DIR/skills/elvis/SKILL.md" "$REPO_DIR/skills/elvis/tts.py" \
   "$REPO_DIR/skills/elvis/kokoro_gen.py" "$REPO_DIR/skills/elvis/studio.py" \
   "$SKILL_DIR/"
chmod +x "$SKILL_DIR/tts.py" "$SKILL_DIR/kokoro_gen.py" "$SKILL_DIR/studio.py"

echo "3/4 Conferindo o ffmpeg."
if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "Atenção: ffmpeg não encontrado. Instale para converter wav em mp3."
  echo "macOS: brew install ffmpeg"
  echo "Linux: sudo apt install ffmpeg"
fi

echo "4/4 Kokoro grátis."
if [ "$WITH_KOKORO" -eq 1 ]; then
  if [ -d "$SKILL_DIR/.venv-kokoro" ] && [ -f "$SKILL_DIR/models/kokoro-v1.0.onnx" ]; then
    echo "Kokoro já está instalado."
  else
    bash "$REPO_DIR/setup_kokoro.sh"
  fi
else
  echo "Pulado. Rode depois: bash setup_kokoro.sh"
fi

echo
echo "Pronto."
echo "Agente: $AGENT_DIR/elvis.md"
echo "Skill:  $SKILL_DIR"
echo
echo "Para usar a ElevenLabs, salve a chave em ~/.config/elevenlabs_key"
echo "ou exporte ELEVENLABS_API_KEY."
echo "Para anexar no Notion, instale o CLI ntn."
echo
echo "Abra o OpenCode e digite: Elvis"

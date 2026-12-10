# Elvis

Agente de voz das aulas, feito para o [OpenCode](https://opencode.ai).

Ele pega o texto da lição, gera o mp3 e coloca o áudio no Notion, ao lado do texto. Funciona com duas engines: ElevenLabs, que é paga e tem voz mais natural, e Kokoro, que é grátis e roda local.

## O que ele faz

- Narra texto de lição em inglês ou francês.
- Gera o mp3 com ElevenLabs ou Kokoro, você escolhe.
- Confere a duração com ffprobe antes de entregar.
- Anexa o áudio na página do Notion em bloco de duas colunas, com o player no meio da altura do texto.
- Tem um estúdio local para gerar áudio sem terminal, com mix de vozes e modo diálogo.

## As duas engines

| Engine | Custo | Voz | Roda onde |
| --- | --- | --- | --- |
| ElevenLabs | Pago, usa sua conta | American Teacher e Prof de français | Nuvem |
| Kokoro | Grátis | af_heart en-us e ff_siwis fr-fr | Local, no seu Mac, Linux ou Windows |

O padrão é ElevenLabs. Para usar a versão grátis, passe `--engine kokoro`.

## O que você precisa

- Python 3.12.
- [uv](https://docs.astral.sh/uv/).
- ffmpeg, para converter o wav em mp3.
- Chave da ElevenLabs, só se for usar a engine paga.
- O CLI `ntn`, só se for anexar no Notion.

## Instalar no macOS ou Linux

```bash
git clone https://github.com/chrisprofessora1-pixel/elvis-agent.git
cd elvis-agent
bash install.sh
```

O instalador copia o agente para `~/.config/opencode/agents/elvis.md`, copia a skill para `~/.agents/skills/elvis` e monta o Kokoro com modelos e ambiente Python.

Se você já tem o Kokoro e quer só os arquivos:

```bash
bash install.sh --no-kokoro
```

Se ainda não tem o uv:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

## Instalar no Windows

No PowerShell:

```powershell
git clone https://github.com/chrisprofessora1-pixel/elvis-agent.git
cd elvis-agent
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

Para pular o Kokoro: `.\install.ps1 -NoKokoro`.

O instalador confere o `ffmpeg` e o `ntn`, e no fim gera um wav de teste com o Kokoro. `ffmpeg` instala com `winget install Gyan.FFmpeg` e o `ntn` com `npm install -g @notionhq/cli`.

No Windows, use sempre `--file` em vez de `--text`, para os acentos do francês e do italiano não quebrarem no console.

Se ainda não tem o uv:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

## Chave da ElevenLabs

Salve a chave em `~/.config/elevenlabs_key`, com `chmod 600`. Ou exporte `ELEVENLABS_API_KEY`.

O agente nunca mostra, nunca registra e nunca cola a chave em lugar nenhum.

## Como usar

Fale com o OpenCode:

```text
Elvis, narra esse diálogo em inglês e coloca na página do Notion.
```

Ou chame o script direto:

```bash
# Inglês com ElevenLabs
python3 ~/.agents/skills/elvis/tts.py \
  --voice teacher --file /tmp/script.txt --out lesson.mp3

# Francês com ElevenLabs
python3 ~/.agents/skills/elvis/tts.py \
  --voice francais --file /tmp/script-fr.txt --out lesson-fr.mp3

# Inglês grátis com Kokoro
python3 ~/.agents/skills/elvis/tts.py --engine kokoro \
  --voice teacher --file /tmp/script.txt --out lesson.mp3

# Gerar e anexar no Notion
python3 ~/.agents/skills/elvis/tts.py --engine kokoro \
  --voice teacher --file /tmp/script.txt --out lesson.mp3 \
  --attach PAGE_ID
```

Texto corrido também funciona: `--text "Hello class."`.

## Vozes

ElevenLabs:

| Nome | Voz |
| --- | --- |
| `teacher` | American Teacher |
| `francais` | Prof de français |

Kokoro:

| Nome | Voz | Idioma |
| --- | --- | --- |
| `teacher` | af_heart | en-us |
| `francais` | ff_siwis | fr-fr |

Dá para trocar com `--kokoro-voice`, mudar o idioma com `--lang` e ajustar a velocidade com `--speed`.

## Estúdio

```bash
python3 ~/.agents/skills/elvis/studio.py
```

Abre em http://localhost:8765. Tem o mix Bella+Sarah, vozes masculinas e modo diálogo com dois personagens.

## Layout no Notion

O padrão da casa:

- Página de dialogue ou listening em full width.
- Bloco de duas colunas logo abaixo da introdução.
- Coluna esquerda com 44%, vazios e depois o player, para o áudio ficar centralizado na vertical.
- Coluna direita com 56%, com o texto do diálogo.
- Cerca de metade de vazios em relação ao número de linhas do texto.

## Estrutura

```text
elvis-agent/
  opencode/agents/elvis.md       agente do OpenCode
  skills/elvis/SKILL.md          manual da skill
  skills/elvis/tts.py            gera o mp3 e anexa no Notion
  skills/elvis/kokoro_gen.py     motor local, com modo diálogo
  skills/elvis/studio.py         estúdio local no navegador
  install.sh                     instalador macOS e Linux
  install.ps1                    instalador Windows
  setup_kokoro.sh                ambiente e modelos do Kokoro
```

Modelos e ambiente Python ficam fora do git, com `.gitignore`. O instalador baixa tudo.

## Licença

MIT. Copyright (c) 2026 Chris Castelli.

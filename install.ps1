param(
    [string]$RepoDir = $PSScriptRoot,
    [switch]$NoKokoro
)

$ErrorActionPreference = "Stop"

Write-Host "Elvis: instalando o agente e a skill."

$configDir = Join-Path $HOME ".config\opencode"
$agentDir = Join-Path $configDir "agents"
$skillDir = Join-Path $HOME ".agents\skills\elvis"

New-Item -ItemType Directory -Force -Path $agentDir | Out-Null
New-Item -ItemType Directory -Force -Path $skillDir | Out-Null

$agentFile = Join-Path $agentDir "elvis.md"
if (Test-Path $agentFile) {
    $backup = "$agentFile.bak.$(Get-Date -Format 'yyyyMMddHHmmss')"
    Copy-Item $agentFile $backup
    Write-Host "Versao anterior guardada em: $backup"
}
Copy-Item (Join-Path $RepoDir "opencode\agents\elvis.md") $agentFile -Force

foreach ($file in @("SKILL.md", "tts.py", "kokoro_gen.py", "studio.py")) {
    Copy-Item (Join-Path $RepoDir "skills\elvis\$file") (Join-Path $skillDir $file) -Force
}

if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    Write-Host "Atencao: ffmpeg nao encontrado. Instale para converter wav em mp3."
    Write-Host "Windows: winget install Gyan.FFmpeg"
}

if (-not (Get-Command ntn -ErrorAction SilentlyContinue)) {
    Write-Host "Atencao: ntn nao encontrado. Instale para anexar audio no Notion."
    Write-Host "Windows: npm install -g @notionhq/cli"
}

if (-not $NoKokoro) {
    $venvDir = Join-Path $skillDir ".venv-kokoro"
    $modelsDir = Join-Path $skillDir "models"
    $model = Join-Path $modelsDir "kokoro-v1.0.onnx"
    $voices = Join-Path $modelsDir "voices-v1.0.bin"

    if ((Test-Path (Join-Path $venvDir "Scripts\python.exe")) -and (Test-Path $model)) {
        Write-Host "Kokoro ja esta instalado."
    } else {
        $uv = Get-Command uv -ErrorAction SilentlyContinue
        if (-not $uv) {
            Write-Host "Erro: o uv nao esta instalado."
            Write-Host "Instale com: powershell -ExecutionPolicy ByPass -c \"irm https://astral.sh/uv/install.ps1 | iex\""
            exit 1
        }

        New-Item -ItemType Directory -Force -Path $modelsDir | Out-Null

        Write-Host "1/2 Criando o ambiente Python 3.12."
        uv venv --python 3.12 $venvDir
        uv pip install --python (Join-Path $venvDir "Scripts\python.exe") `
            kokoro-onnx==0.6.1 soundfile numpy

        Write-Host "2/2 Baixando os modelos (cerca de 337 MB)."
        $baseUrl = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
        if (-not (Test-Path $model)) {
            Invoke-WebRequest -Uri "$baseUrl/kokoro-v1.0.onnx" -OutFile $model
        }
        if (-not (Test-Path $voices)) {
            Invoke-WebRequest -Uri "$baseUrl/voices-v1.0.bin" -OutFile $voices
        }
    }
}

Write-Host ""
Write-Host "Pronto."
Write-Host "Agente: $agentFile"
Write-Host "Skill:  $skillDir"
Write-Host ""

if (-not $NoKokoro) {
    Write-Host "Testando o Kokoro com uma frase curta."
    $tmpTxt = Join-Path $env:TEMP "elvis-test.txt"
    $tmpWav = Join-Path $env:TEMP "elvis-test.wav"
    "Hello, this is a short test of the free voice." | Out-File -FilePath $tmpTxt -Encoding utf8
    & (Join-Path $skillDir ".venv-kokoro\Scripts\python.exe") (Join-Path $skillDir "kokoro_gen.py") `
        --voice af_heart --lang en-us --file $tmpTxt --out $tmpWav
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Kokoro funcionando. Teste salvo em $tmpWav"
    } else {
        Write-Host "Atencao: o teste do Kokoro falhou. Veja a mensagem acima."
    }
}

Write-Host "Para usar a ElevenLabs, salve a chave em $HOME\.config\elevenlabs_key"
Write-Host "ou defina a variavel ELEVENLABS_API_KEY."
Write-Host "Abra o OpenCode e digite: Elvis"

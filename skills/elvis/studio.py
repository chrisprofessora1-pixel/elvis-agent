#!/usr/bin/env python3
"""Elvis Studio - paginazinha local para gerar audio Kokoro sem terminal.
Uso: python3 /Users/maria/.agents/skills/elvis/studio.py
Abre em: http://localhost:8765
Para parar: Ctrl+C no terminal.
"""
import json
import os
import subprocess
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

PORT = 8765
BASE_DIR = Path(__file__).resolve().parent
KOKORO_GEN = str(BASE_DIR / "kokoro_gen.py")
KOKORO_VENV = BASE_DIR / ".venv-kokoro" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
KOKORO_PYTHON = str(KOKORO_VENV) if KOKORO_VENV.exists() else sys.executable
VOICE_MAP = {
    "mix": ("blend_bella_sarah", "en-us", "Mix Bella+Sarah (mais natural)"),
    "bella": ("af_bella", "en-us", "Bella (EN, suave)"),
    "sarah": ("af_sarah", "en-us", "Sarah (EN, natural)"),
    "nicole": ("af_nicole", "en-us", "Nicole (EN, calma)"),
    "emma": ("bf_emma", "en-gb", "Emma (EN britanica)"),
    "teacher": ("af_heart", "en-us", "Heart (EN, padrao)"),
    "michael": ("am_michael", "en-us", "Michael (EN, masculina)"),
    "francais": ("ff_siwis", "fr-fr", "Siwis (FR, padrao)"),
    "sarah_fr": ("af_sarah", "fr-fr", "Sarah fala FR"),
    "emma_fr": ("bf_emma", "fr-fr", "Emma fala FR"),
}

def humanize_text(text):
    import re
    t = text.strip()
    t = re.sub(r"\s+", " ", t)
    t = t.replace("...", ". ")
    t = re.sub(r"\s*([,.!?;:])\s*", r"\1 ", t)
    t = re.sub(r"\s{2,}", " ", t)
    if t and t[-1] not in ".!?":
        t += "."
    return t.strip()

VOICE_OPTIONS = """<option value="mix" selected>Mix Bella+Sarah (mais natural)</option><option value="bella">Bella (EN, suave)</option><option value="sarah">Sarah (EN, natural)</option><option value="nicole">Nicole (EN, calma)</option><option value="emma">Emma (EN britanica)</option><option value="teacher">Heart (EN, padrao)</option><option value="michael">Michael (EN, masculina)</option><option value="francais">Siwis (FR, padrao)</option><option value="sarah_fr">Sarah fala FR</option><option value="emma_fr">Emma fala FR</option>"""

HTML = """<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Elvis Studio — Kokoro grátis</title>
<style>
body{font-family:system-ui,sans-serif;max-width:640px;margin:32px auto;padding:0 16px;background:#fafafa;color:#222}
h1{font-size:22px}h2{font-size:17px;margin-top:28px;border-top:1px solid #ddd;padding-top:18px}textarea{width:100%;height:140px;padding:10px;font-size:15px}
.row{display:flex;gap:12px;margin:12px 0;align-items:center;flex-wrap:wrap}
select,input[type=number]{padding:8px;font-size:15px}
button{background:#111;color:#fff;border:0;padding:12px 20px;font-size:16px;border-radius:8px;cursor:pointer}
button:disabled{opacity:.5}audio{width:100%;margin-top:12px}#status,#status2{margin:10px 0;color:#555}a{color:#111}
small{color:#666}
</style></head><body>
<h1>Elvis Studio — voz grátis (Kokoro)</h1>
<h2>1. Uma voz</h2>
<textarea id="t" placeholder="Cole uma frase curta e teste cada voz. Ex: Hello, how are you today?"></textarea>
<div class="row">
<label>Voz: <select id="v">""" + VOICE_OPTIONS + """</select></label>
<label>Velocidade: <input id="s" type="number" value="0.9" step="0.05" min="0.7" max="1.1" style="width:70px"></label>
<button id="b" onclick="gerar()">Gerar áudio</button>
</div>
<p style="font-size:13px;color:#666">Dica: voz mais lenta, 0.85 a 0.95, soa mais humana. Frase curta com virgula ajuda muito.</p>
<div id="status"></div>
<audio id="a" controls style="display:none"></audio><br>
<a id="d" style="display:none" download="elvis-kokoro.mp3">Baixar mp3</a>
<h2>2. Diálogo (2 vozes)</h2>
<p><small>Uma linha por fala. Pode usar nomes, eles não saem no áudio.<br>Primeiro nome vira Voz A (mulher), segundo vira Voz B (homem). Exemplo:<br>Ana: Hi, how are you?<br>Paul: I am good, thanks. And you?</small></p>
<textarea id="t2" style="height:120px" placeholder="Ana: Hi, how are you?&#10;Paul: I am good, thanks. And you?">Ana: Hi, how are you?
Paul: I am good, thanks. And you?
Ana: Great, let us practice together.</textarea>
<div class="row">
<label>Voz A: <select id="va">""" + VOICE_OPTIONS + """</select></label>
<label>Voz B: <select id="vb"><option value="michael">Michael (EN, masculina)</option><option value="bella">Bella (EN, suave)</option><option value="sarah">Sarah (EN, natural)</option><option value="nicole">Nicole (EN, calma)</option><option value="emma">Emma (EN britanica)</option><option value="teacher">Heart (EN, padrao)</option><option value="francais">Siwis (FR, padrao)</option></select></label>
<label>Velocidade: <input id="s2" type="number" value="0.9" step="0.05" min="0.7" max="1.1" style="width:70px"></label>
<button id="b2" onclick="gerarDialogo()">Gerar diálogo</button>
</div>
<div id="status2"></div>
<audio id="a2" controls style="display:none"></audio><br>
<a id="d2" style="display:none" download="elvis-dialogo.mp3">Baixar diálogo</a>
<script>
async function gerar(){
const b=document.getElementById('b'),st=document.getElementById('status');
b.disabled=true;st.textContent='Gerando... (alguns segundos)';
try{
const r=await fetch('/api/tts',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({text:document.getElementById('t').value,voice:document.getElementById('v').value,speed:parseFloat(document.getElementById('s').value)||0.9})});
if(!r.ok){st.textContent='Erro: '+await r.text();b.disabled=false;return;}
const blob=await r.blob(),url=URL.createObjectURL(blob);
const a=document.getElementById('a');a.src=url;a.style.display='block';a.play();
const d=document.getElementById('d');d.href=url;d.style.display='inline';
st.textContent='Pronto! Ouça acima ou baixe o mp3.';
}catch(e){st.textContent='Erro: '+e.message;}
b.disabled=false;
}
async function gerarDialogo(){
const b=document.getElementById('b2'),st=document.getElementById('status2');
b.disabled=true;st.textContent='Gerando diálogo... (alguns segundos)';
try{
const r=await fetch('/api/dialogue',{method:'POST',headers:{'Content-Type':'application/json'},
body:JSON.stringify({text:document.getElementById('t2').value,voice_a:document.getElementById('va').value,voice_b:document.getElementById('vb').value,speed:parseFloat(document.getElementById('s2').value)||0.9})});
if(!r.ok){st.textContent='Erro: '+await r.text();b.disabled=false;return;}
const blob=await r.blob(),url=URL.createObjectURL(blob);
const a=document.getElementById('a2');a.src=url;a.style.display='block';a.play();
const d=document.getElementById('d2');d.href=url;d.style.display='inline';
st.textContent='Pronto! Diálogo gerado.';
}catch(e){st.textContent='Erro: '+e.message;}
b.disabled=false;
}
</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass
    def do_GET(self):
        if self.path in ("/", "/index.html"):
            data = HTML.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
        elif self.path == "/health":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")
        else:
            self.send_response(404)
            self.end_headers()
    def do_POST(self):
        if self.path not in ("/api/tts", "/api/dialogue"):
            self.send_response(404)
            self.end_headers()
            return
        try:
            n = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(n) or b"{}")
            is_dialogue = (self.path == "/api/dialogue")
            raw_text = (body.get("text") or "").strip()
            speed = float(body.get("speed", 0.9))
            if not raw_text:
                return self._err(400, "Digite um texto primeiro.")
            if len(raw_text) > 5000:
                return self._err(400, "Texto muito longo (máx 5000 caracteres).")
            speed = max(0.7, min(1.1, speed))
            if is_dialogue:
                va_key = body.get("voice_a", "bella")
                vb_key = body.get("voice_b", "michael")
                k_voice_a, k_lang_a, _l1 = VOICE_MAP.get(va_key, VOICE_MAP["bella"])
                k_voice_b, k_lang_b, _l2 = VOICE_MAP.get(vb_key, VOICE_MAP["michael"])
                text = raw_text
                gen_args = [KOKORO_PYTHON, KOKORO_GEN,
                            "--voice-a", k_voice_a, "--lang-a", k_lang_a,
                            "--voice-b", k_voice_b, "--lang-b", k_lang_b,
                            "--file", None, "--out", None,
                            "--speed", str(speed)]
            else:
                text = humanize_text(raw_text)
                voice_key = body.get("voice", "bella")
                k_voice, k_lang, _label = VOICE_MAP.get(voice_key, VOICE_MAP["bella"])
                gen_args = [KOKORO_PYTHON, KOKORO_GEN, "--voice", k_voice,
                            "--lang", k_lang, "--file", None, "--out", None,
                            "--speed", str(speed)]
            with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
                f.write(text)
                txt = f.name
            wav = txt + ".wav"
            mp3 = txt + ".mp3"
            try:
                cmd = [x for x in gen_args]
                fi = cmd.index("--file")
                cmd[fi + 1] = txt
                oi = cmd.index("--out")
                cmd[oi + 1] = wav
                r = subprocess.run(cmd,
                                   capture_output=True, text=True, timeout=300)
                if r.returncode != 0:
                    return self._err(500, "Kokoro falhou: " + (r.stderr or r.stdout)[-500:])
                c = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav,
                                    "-codec:a", "libmp3lame", "-b:a", "192k", mp3],
                                   capture_output=True, text=True, timeout=60)
                if c.returncode != 0 or not os.path.exists(mp3):
                    return self._err(500, "Conversão mp3 falhou.")
                data = open(mp3, "rb").read()
                self.send_response(200)
                self.send_header("Content-Type", "audio/mpeg")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            finally:
                for p in (txt, wav, mp3):
                    try:
                        os.unlink(p)
                    except OSError:
                        pass
        except Exception as e:
            self._err(500, f"Erro: {e}")
    def _err(self, code, msg):
        data = msg.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

if __name__ == "__main__":
    print(f"Elvis Studio em http://localhost:{PORT}  (Ctrl+C para parar)")
    HTTPServer(("127.0.0.1", PORT), H).serve_forever()

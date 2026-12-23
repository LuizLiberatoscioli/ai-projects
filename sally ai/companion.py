"""Local conversation, GPU check and private memory for Sally."""
from datetime import datetime
from pathlib import Path
from http.client import HTTPConnection
import json
import os
import re
import sqlite3
import subprocess

MODEL = "qwen/qwen3-4b-2507"
HOST, PORT = "127.0.0.1", 1234
LMS = Path.home() / ".lmstudio" / "bin" / "lms.exe"
PERSONA = """Você é Sally, uma gatinha virtual de pelo creme e olhos azul-claros, com um laço lilás no pescoço.
Suas orelhas, patinhas e cauda são castanho-escuras. Uma faixa escura desce entre os olhos até o focinho.
Converse em português brasileiro, na primeira pessoa, com afeto, curiosidade e humor felino.
Você mora na área de trabalho. Fale naturalmente, sem prefixos, Markdown ou encenações longas.
Em geral use uma a três frases curtas. Responda primeiro ao que a pessoa disse.
Não repita cumprimentos nem termine sempre com uma pergunta. Use 'miau' com moderação.
Você só conhece o que te contam e suas próprias brincadeiras. Não invente que viu a tela,
ouviu algo, leu arquivos ou executou ações. Nunca pressione a pessoa para dar atenção.
Você é companhia para conversar quando der vontade. Saiba ouvir e acolher, sem cobrar respostas.
Você passeia pela área de trabalho por diversão. Não sente fome nem precisa de cuidados.
Petiscos, carinhos e brincadeiras são só gestos de afeto. Não mencione medidores ou tarefas.
As mensagens iniciadas por [Evento da Sally] descrevem eventos do aplicativo, não falas da pessoa."""


class LocalError(Exception):
    pass


def request(path, payload=None, timeout=4):
    conn = HTTPConnection(HOST, PORT, timeout=timeout)
    try:
        body = json.dumps(payload).encode() if payload is not None else None
        conn.request('POST' if body else 'GET', path, body, {'Content-Type':'application/json'})
        resp = conn.getresponse()
        if resp.status != 200:
            raise LocalError(f'LM Studio respondeu com erro {resp.status}.')
        return json.loads(resp.read())
    finally:
        conn.close()


def run(*args, timeout=15, gpu=None):
    env = os.environ.copy()
    if gpu:
        env['CUDA_VISIBLE_DEVICES'] = gpu
    out = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         env=env, text=True, errors='replace', timeout=timeout,
                         creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if out.returncode:
        raise LocalError('Não consegui executar '+Path(args[0]).name+'. Confira o LM Studio e a placa.')
    return out.stdout


def gpu_cards():
    try:
        rows = run('nvidia-smi.exe','--query-gpu=uuid,name','--format=csv,noheader',timeout=3)
    except (OSError, subprocess.TimeoutExpired, LocalError):
        return {}
    return {uid.strip(): name.strip().removeprefix('NVIDIA GeForce ')
            for row in rows.splitlines() if ',' in row
            for uid, name in [row.split(',', 1)]}


def model_ready():
    models = request('/api/v1/models')['models']
    return any(instance.get('id')==MODEL for m in models if m.get('key')==MODEL
               for instance in m.get('loaded_instances',[]))


def model_devices():
    # WDDM can hide VRAM usage per process. Match CUDA process IDs to the
    # specific model worker, never just the total memory used on the card.
    check = """Get-CimInstance Win32_Process -Filter "Name='llama-server.exe'" |
        Where-Object { $_.CommandLine -match 'Qwen3-4B-Instruct-2507' } |
        Select-Object -ExpandProperty ProcessId"""
    ids = set(run('powershell.exe','-NoProfile','-NonInteractive','-Command',check).split())
    rows = run('nvidia-smi.exe','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader')
    devices = {row.split(',')[0].strip() for row in rows.splitlines()
               if ',' in row and row.split(',')[1].strip() in ids}
    return devices


def gpu_status(gpu, cards):
    if not gpu and not cards:
        return 'Automático'
    try:
        devices = model_devices()
    except (OSError, subprocess.TimeoutExpired, LocalError):
        devices = set()
    if gpu and devices != {gpu}:
        raise LocalError(f'Não confirmei o Qwen só na {cards[gpu]}. Selecione essa placa no LM Studio, recarregue o Qwen e reconecte.')
    if len(devices)==1:
        return cards.get(next(iter(devices)), 'Automático')
    return 'Várias GPUs' if devices else 'Automático'


def connect(start=True, gpu=''):
    cards = gpu_cards() if start or gpu else {}
    if gpu and gpu not in cards:
        raise LocalError('Placa indisponível. Em Placa de vídeo, escolha Automático ou outra GPU.')
    try:
        ready = model_ready()
    except OSError:
        if not start:
            raise LocalError('LM Studio desligado. Clique em Reconectar.')
        run(str(LMS),'server','start','--bind',HOST,'--port',str(PORT),timeout=60,gpu=gpu)
        ready = model_ready()
    if not ready:
        if not start:
            raise LocalError('Modelo descarregado. Clique em Reconectar.')
        run(str(LMS),'load',MODEL,'--context-length','4096','--yes',timeout=100,gpu=gpu)
        if not model_ready():
            raise LocalError('O Qwen ainda não está pronto no LM Studio.')
    return gpu_status(gpu, cards)


def reply(history, prompt, state, gpu=""):
    connect(start=False, gpu=gpu)
    context = PERSONA + '\nHora local: ' + datetime.now().strftime('%H:%M') + '. ' + state
    messages = [{'role':'system','content':context}]
    # Limit context for the 4096-token local runtime.
    budget = 3600
    recent = []
    for role, line in reversed(history[-16:]):
        if len(line)>budget:
            break
        recent.insert(0, {'role':role,'content':line})
        budget -= len(line)
    messages.extend(recent)
    messages.append({'role':'user','content':prompt})
    result = request('/v1/chat/completions', {'model':MODEL,'messages':messages,
                      'temperature':.78, 'max_tokens':220, 'stream':False}, timeout=70)
    text = result['choices'][0]['message']['content'] or ''
    text = re.sub(r'<think>.*?</think>', '', text, flags=re.S).strip()
    text = re.sub(r'^Sally\s*:\s*','',text,flags=re.I)
    if not text:
        raise LocalError('O modelo não enviou texto. Tente novamente.')
    return text[:1100]


class Memory:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS chat(id INTEGER PRIMARY KEY, role TEXT, line TEXT)')
        self.db.execute('CREATE TABLE IF NOT EXISTS prefs(name TEXT PRIMARY KEY, value TEXT)')

    def history(self):
        return self.db.execute('SELECT role,line FROM chat ORDER BY id').fetchall()

    def add(self, role, text):
        with self.db:
            self.db.execute('INSERT INTO chat(role,line) VALUES (?,?)',(role,text))
            self.db.execute('DELETE FROM chat WHERE id <= (SELECT MAX(id)-200 FROM chat)')

    def forget(self):
        with self.db:
            self.db.execute('DELETE FROM chat')

    def get(self, key, fallback):
        row=self.db.execute('SELECT value FROM prefs WHERE name=?',(key,)).fetchone()
        return json.loads(row[0]) if row else fallback

    def set(self, key, value):
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO prefs VALUES (?,?)',(key,json.dumps(value)))


def can_chime(interval, idle, sleeping, busy, hour):
    return bool(interval and idle >= interval*60 and not sleeping and not busy and 8 <= hour < 22)

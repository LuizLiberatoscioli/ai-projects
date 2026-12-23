"""Restore optional voice assets on a new Windows installation."""
from pathlib import Path
import subprocess
import urllib.request
import venv

root = Path(__file__).resolve().parent
python = root/'.venv'/'Scripts'/'python.exe'
if not python.exists():
    venv.create(root/'.venv', with_pip=True)
subprocess.run([str(python), '-m', 'pip', 'install', '--only-binary=:all:',
                '-r', str(root/'requirements-voice.txt')], check=True)
models = root/'audio-models'
for repo, folder, names in (
    ('https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0',
     models, ['kokoro-v1.0.onnx','voices-v1.0.bin']),
    ('brunodbarros/piper-tts-pt_BR-helena-medium', models,
     ['pt_BR-helena-medium.onnx.json','pt_BR-helena-medium.onnx']),
    ('Systran/faster-whisper-small', models/'whisper',
     ['config.json','tokenizer.json','vocabulary.txt','model.bin'])
):
    folder.mkdir(exist_ok=True, parents=True)
    for name in names:
        dest = folder/name
        if not dest.exists():
            print('Baixando', name)
            temp = dest.with_suffix(dest.suffix+'.part')
            base = repo if repo.startswith('https://') else f'https://huggingface.co/{repo}/resolve/main'
            urllib.request.urlretrieve(f'{base}/{name}', temp)
            temp.replace(dest)
subprocess.run([str(python), '-c', 'from voice import engines; engines()'],cwd=root,check=True)
print('Voz instalada. Abra a Sally.')

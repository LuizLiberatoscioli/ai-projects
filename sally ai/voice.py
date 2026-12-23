"""Offline voice turns. Only the worker opens audio devices."""
from functools import lru_cache
from pathlib import Path
from queue import Queue
import re
import sys
import threading

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / 'audio-models'
RATE = 16000
PROFILES = {'alegre':'Sally alegre', 'suave':'Sally suave', 'dora':'Dora', 'helena':'Helena original'}
DEFAULT = 'alegre'
SAMPLE = 'Oi, eu sou a Sally! Como foi o seu dia? Quer conversar comigo?'


def local_packages():
    # Existing Windows shortcuts may still use the system interpreter.
    if sys.prefix == sys.base_prefix:
        packages = ROOT / '.venv' / 'Lib' / 'site-packages'
        if packages.is_dir() and str(packages) not in sys.path:
            sys.path.insert(0, str(packages))

@lru_cache(maxsize=1)
def recognizer():
    local_packages()
    from faster_whisper import WhisperModel
    return WhisperModel(str(MODELS/'whisper'), device='cpu', compute_type='int8',
                        cpu_threads=4, local_files_only=True)


@lru_cache(maxsize=1)
def kokoro():
    local_packages()
    from kokoro_onnx import Kokoro
    return Kokoro(str(MODELS/'kokoro-v1.0.onnx'),str(MODELS/'voices-v1.0.bin'))


@lru_cache(maxsize=4)
def speaker(profile):
    local_packages()
    if profile=='helena':
        from piper_tts import PiperVoice
        piper=PiperVoice.load(str(MODELS/'pt_BR-helena-medium.onnx'))
        return piper.config.sample_rate, lambda text: (c.audio_float_array for c in piper.synthesize(text))
    engine=kokoro()
    style=engine.get_voice_style('pf_dora')
    speed=1.0
    pitch=1.0
    if profile=='alegre':
        style=.65*style+.35*engine.get_voice_style('af_heart')
        speed=1.04
        pitch=1.075
    elif profile=='suave':
        style=.7*style+.3*engine.get_voice_style('af_sky')
        pitch=1.045

    def generate(text):
        import numpy as np
        for sentence in re.split(r'(?<=[.!?])\s+', text):
            if not re.search(r'\w',sentence):
                continue
            audio,_=engine.create(sentence, voice=style, speed=speed, lang='pt-br')
            if pitch!=1:
                audio=np.interp(np.arange(0,len(audio),pitch),np.arange(len(audio)),audio).astype('float32')
            yield audio
    return 24000,generate


def engines(profile=DEFAULT):
    return recognizer(),speaker(profile)


def utterance(stream, stop, continuous):
    """Keep a short pre-roll, stop after a pause or 25 seconds of speech."""
    import numpy as np
    from faster_whisper.vad import get_speech_timestamps
    blocks = []
    started = False
    count = 0
    while not stop.is_set():
        samples, _ = stream.read(1600)
        blocks.append(samples[:, 0].copy())
        count += 1
        if count % 3:
            continue
        recent = np.concatenate(blocks[-18:])
        spans = get_speech_timestamps(recent, min_speech_duration_ms=180,
                                      min_silence_duration_ms=250, speech_pad_ms=60)
        if spans:
            started = True
        if started:
            if not spans or len(recent)-spans[-1]['end'] >= int(.85*RATE) or len(blocks)>=250:
                return np.concatenate(blocks)
        else:
            blocks = blocks[-12:]
            if not continuous and count >= 120:
                return None


def recognize(model, audio):
    parts, _ = model.transcribe(audio, language='pt', beam_size=2,
                                condition_on_previous_text=False)
    return ' '.join(p.text.strip() for p in parts if p.no_speech_prob < .7).strip()


def speech(voice, text):
    import numpy as np
    clean = re.sub(r'[^\w\s.,!?…:;À-ÿ-]', '', text).strip()
    if clean:
        rate,generate=voice
        for chunk in generate(clean):
            yield chunk
            yield np.zeros(int(.14*rate), dtype='float32')


def play(voice, text, stop, notify):
    import sounddevice as sd
    if stop.is_set():
        return
    with sd.OutputStream(samplerate=voice[0], channels=1,
                         dtype='float32', latency='low') as output:
        for samples in speech(voice, text):
            notify('speaking')
            for i in range(0, len(samples), 1024):
                if stop.is_set():
                    output.abort()
                    return
                output.write(samples[i:i+1024])


def cat_sound(mode, stop):
    """Short, low-volume synthesized purr or meow, independent of the chat."""
    local_packages()
    try:
        import numpy as np
        import sounddevice as sd
    except (ImportError, OSError):
        return
    try:
        rate = 44100
        duration = 1.9 if mode=='pet' else .64
        t = np.arange(int(duration*rate))/rate
        if mode=='pet':
            phase = 2*np.pi*26*t + .65*np.sin(7*t)
            signal = sum(np.sin(k*phase)/k for k in range(3,14))
            signal *= .06*(.65+.35*np.cos(8*t))
        else:
            hz = np.interp(t, [0,.09,.19,.33,.55,.64], [420,655,752,691,415,340])
            phase = 2*np.pi*np.cumsum(hz+9*np.sin(63*t))/rate
            signal = .045*(np.sin(phase)+.65*np.sin(2*phase)+.3*np.sin(3*phase))
        data = (signal*np.sin(np.pi*t/duration)).astype('float32')
        if stop.is_set():return
        with sd.OutputStream(samplerate=rate,channels=1,dtype='float32',latency='low') as output:
            for i in range(0,len(data),1024):
                if stop.is_set():
                    output.abort()
                    break
                output.write(data[i:i+1024])
    except (sd.PortAudioError, OSError, RuntimeError):
        return


class Session:
    """One cancellable conversation. Tk supplies replies through a queue."""
    def __init__(self, continuous, events, profile=DEFAULT, preview=False):
        self.profile=profile
        self.preview=preview
        self.continuous = continuous
        self.events = events
        self.stop = threading.Event()
        self.answers = Queue()
        self.failed = False

    def cancel(self):
        self.stop.set()
        self.answers.put(None)

    def notify(self, kind, data=None):
        self.events.put((self, kind, data))

    def run(self):
        problem = 'Não consegui carregar a voz. Confira a instalação dos modelos.'
        try:
            voice=speaker(self.profile)
            if self.preview:
                problem='Confira a saída de som do Windows.'
                play(voice, SAMPLE, self.stop, self.notify)
                return
            model=recognizer()
            import sounddevice as sd
            while not self.stop.is_set():
                problem = 'Confira o microfone padrão e a permissão de áudio do Windows.'
                with sd.InputStream(samplerate=RATE, channels=1, dtype='float32') as mic:
                    self.notify('listening')
                    audio = utterance(mic, self.stop, self.continuous)
                if self.stop.is_set():
                    return
                if audio is None:
                    self.notify('error', 'Não ouvi sua voz. Clique em Falar para tentar de novo.')
                    return
                problem = 'Não consegui transcrever a fala. Tente novamente.'
                self.notify('processing')
                line = recognize(model, audio)
                if self.stop.is_set():
                    return
                if not line:
                    if self.continuous:
                        continue
                    self.notify('error', problem)
                    return
                self.notify('question', line)
                answer = self.answers.get()
                if not answer or self.stop.is_set():
                    return
                problem = 'Confira a saída de som padrão do Windows.'
                self.notify('preparing')
                play(voice, answer, self.stop, self.notify)
                if not self.continuous or self.stop.wait(.35):
                    return
        except Exception as exc:
            self.notify('error', f'{problem} ({type(exc).__name__})')
        finally:
            self.notify('done')

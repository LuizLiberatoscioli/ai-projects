"""End-to-end local voice test with synthetic input and silent output."""
import runpy
import sys
import tempfile
import time
import tkinter as tk
from pathlib import Path
from unittest.mock import patch
import voice

model, speaker = voice.engines()
import numpy as np
import sounddevice as sd

rate = speaker[0]
samples = np.concatenate(list(voice.speech(speaker, 'Oi, eu sou a Sally. Como foi o seu dia?')))
audio = np.interp(np.arange(0, len(samples), rate/voice.RATE),
                  np.arange(len(samples)), samples).astype('float32')
audio = np.pad(audio, (8000, 48000))


class Microphone:
    opened = 0
    active = False

    def __init__(self, **kwargs):
        self.i = 0

    def __enter__(self):
        assert not Microphone.active
        Microphone.active = True
        Microphone.opened += 1
        return self

    def __exit__(self, *args):
        Microphone.active = False

    def read(self, n):
        time.sleep(.01)
        self.i += n
        if Microphone.opened > 2 or self.i > len(audio):
            return np.zeros((n,1), 'float32'), False
        return audio[self.i-n:self.i,None], False


class Speakers:
    frames = 0

    def __init__(self, **kwargs):
        assert not Microphone.active

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def write(self, data):
        assert not Microphone.active
        Speakers.frames += len(data)
        time.sleep(.002)


def wait(predicate):
    deadline = time.monotonic()+60
    while not predicate():
        root.update()
        time.sleep(.01)
        assert time.monotonic()<deadline, (app.audio_label['text'], app.problem)


Sally = runpy.run_path('sally.pyw')['Sally']
with tempfile.TemporaryDirectory() as d, patch.object(sd,'InputStream',Microphone), patch.object(sd,'OutputStream',Speakers):
    root=tk.Tk()
    app=Sally(root,Path(d),test=True)
    try:
        app.open()
        root.update()
        if '--live' in sys.argv:
            app.reconnect()
            wait(lambda: not app.busy)
            assert app.ready, app.problem
        else:
            app.ready=True
            Sally.ask.__globals__['reply']=lambda *args:'Que bom falar com você!'
        assert not Microphone.opened
        assert app.voice_picker.winfo_ismapped() and app.previewbtn.winfo_ismapped()
        for index,key in enumerate(voice.PROFILES):
            app.voice_options.invoke(index)
            assert app.voice_picker['text']==voice.PROFILES[key]
            app.previewbtn.invoke()
            assert app.session.preview and app.session.profile==key
            wait(lambda: app.session is None)
            assert not Microphone.opened and Speakers.frames>rate
            assert app.mem.get('voice_profile','')==key
            Speakers.frames=0
        app.profile.set(voice.DEFAULT)
        app.choose_voice()
        for mode in ('pet','play'):
            voice.cat_sound(mode,voice.threading.Event())
            assert Speakers.frames>0
            Speakers.frames=0
        app.talkbtn.invoke()
        wait(lambda: app.session is None)
        print(ascii(app.mem.history()), ascii(app.audio_label['text']))
        assert Speakers.frames>rate and len(app.mem.history())==2
        assert 'dia' in app.mem.history()[0][1].lower()
        app.freebtn.invoke()
        wait(lambda: Microphone.opened==3 or app.session is None)
        assert Microphone.active and len(app.mem.history())==4
        app.stopbtn.invoke()
        wait(lambda: app.session is None)
        assert not Microphone.active
        app.freebtn.invoke()
        wait(lambda: Microphone.active)
        app.hide()
        wait(lambda: app.session is None)
        assert not Microphone.active
        print('Voice OK')
    finally:
        app.quit()

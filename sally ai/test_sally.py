"""Local smoke tests using an isolated database, including the real model with --live."""
from pathlib import Path
import runpy
import sys
from tempfile import TemporaryDirectory
import tkinter as tk
import time
import companion
from stroll import Stroll
from art import sprite

sys.stdout.reconfigure(errors="backslashreplace")

Sally=runpy.run_path(str(Path(__file__).with_name('sally.pyw')))['Sally']
assert companion.can_chime(45,2700,False,False,12)
assert not companion.can_chime(0,5000,False,False,12)
assert not companion.can_chime(15,5000,False,False,23)
assert not companion.can_chime(30,5000,True,False,11)
assert not companion.can_chime(30,5000,False,True,11)
bounds=(0,0,1200,800)
route=Stroll(0)
x,y=1200,0
directions=set()
for n in range(20000):
    step=route.step(n*.032,x,y,bounds)
    if step:
        a,b,direction,phase=step
        directions.add(direction)
        assert 0<=a<=1200 and 0<=b<=800 and 0<=phase<12
        assert abs(a-x)<=5 and abs(b-y)<=3
        x,y=a,b
assert directions=={'left','right'}
errors=[]
def fail(*args):errors.append(args)
def wait():
    until=time.monotonic()+80
    while app.busy and time.monotonic()<until:
        root.update()
        time.sleep(.02)
    assert not app.busy and app.ready,app.problem
with TemporaryDirectory() as d:
    root=tk.Tk()
    root.report_callback_exception=fail
    root.withdraw()
    app=Sally(root,Path(d),test=True)
    root.update()
    print('Window:',root.winfo_width(),root.winfo_height(),'chat:',app.log.winfo_height())
    assert app.log.winfo_height()>100
    for mode in ['idle','blink','sleep','pet','play','food','talk','wave','left','right','swatleft','swatright','snuggle']:
        for i in range(12):
            img=tk.PhotoImage(data=sprite(mode,i))
            assert img.width()==204 and img.height()==192
    app.hide(); root.update()
    assert app.pet.winfo_ismapped()
    assert not hasattr(app,'stats') and app.interval.get()==0 and app.walking.get()
    app.move_to(app.right-245,app.bottom-225)
    app.mode_until=0
    app.stroll.rest(time.monotonic(),0)
    app.blink=time.monotonic()+60
    def advance(sec):
        end=time.monotonic()+sec
        while time.monotonic()<end:
            root.update()
            time.sleep(.01)
    before=app.x
    advance(1.15)
    print('Walk delta:',app.x-before)
    assert app.x<before
    app.hover(True)
    hold=app.x
    advance(.3)
    assert hold==app.x
    app.hover(False)
    app.walking.set(False)
    app.set_walk()
    advance(.3)
    assert hold==app.x
    app.walking.set(True)
    app.set_walk()
    app.speak('Miau!');root.update()
    assert app.bubble.winfo_ismapped()
    app.open()
    app.stroll.rest(0,0)
    advance(.4)
    assert hold==app.x
    app.act('food')
    app.act('play')
    app.nap()
    assert app.sleeping
    app.routine()
    assert app.sleeping and app.mem.get("stats",None) is None
    app.nap()
    assert not app.sleeping
    if '--live' in sys.argv:
        app.reconnect()
        wait()
        print('Device:',app.device)
        app.card_options()
        cards=companion.gpu_cards()
        if len(cards)==1:
            app.cards.invoke(1)
            wait()
            assert app.mem.get('gpu','')==next(iter(cards))
            assert app.device==next(iter(cards.values()))
            print('Manual:',app.device)
        app.entry.insert(0,'Oi Sally! Que cor é seu lacinho?')
        app.send()
        wait()
        print('Chat:',app.mem.history()[-1][1])
        assert len(app.mem.history())==2
        app.act('pet')
        wait()
        print('Reaction:',app.mem.history()[-1][1])
        assert len(app.mem.history())==3
    app.quit()
    memory=companion.Memory(Path(d)/'sally.sqlite3')
    if '--live' in sys.argv:assert len(memory.history())==3
    memory.forget()
    assert not memory.history()
    memory.db.close()
    assert not errors,errors
print('OK')

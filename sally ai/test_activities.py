import ctypes as c
import runpy
from pathlib import Path
import tempfile
import time
import tkinter as tk
import subprocess
import sys
import activities as a

c.windll.user32.SetProcessDPIAware()
Sally=runpy.run_path('sally.pyw')['Sally']
root=tk.Tk()
root.withdraw()
errors=[]
root.report_callback_exception=lambda *args:errors.append(args)
def wait(seconds):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        root.update()
        time.sleep(.01)

with tempfile.TemporaryDirectory() as folder:
    app=Sally(root,Path(folder),test=True)
    app.hide()
    app.move_to(135,app.bottom-192)
    app.blink=time.monotonic()+90
    app.hover(False)
    app.start_fun('ball')
    wait(.42)
    assert app.toy.winfo_ismapped() and app.x>135,(errors,app.x)
    user=c.windll.user32
    hwnd=user.GetParent(app.toy.winfo_id())
    style=user.GetWindowLongW(hwnd,-20)
    print('Toy style',hex(style))
    assert style&0x80020==0x80020
    hit=user.WindowFromPoint(a.w.POINT(app.toy.winfo_rootx()+25,app.toy.winfo_rooty()+25))
    assert user.GetAncestor(hit,2)!=hwnd
    app.open()
    wait(.15)
    assert app.activity is None and not app.toy.winfo_ismapped()
    app.hide()
    app.start_fun('butterfly')
    wait(.4)
    assert app.toy.winfo_ismapped()
    app.hover(True)
    wait(.1)
    hold=app.x,app.y
    wait(.25)
    assert (app.x,app.y)==hold
    app.hover(False)
    app.start_fun('rest')
    wait(1.6)
    assert app.y==app.bottom-192
    # The Windows venv launcher has a different PID from the Tk window owner.
    child=subprocess.Popen([sys._base_executable,'-c',"""import tkinter as tk
r=tk.Tk()
r.title('Teste temporário da Sally')
r.geometry('470x210+130+320')
r.attributes('-topmost',True)
r.after(7000,r.destroy)
r.mainloop()"""])
    try:
        wait(.65)
        app.start_fun('window')
        assert app.activity and app.activity.window,errors
        handle,edge,x,y=app.activity.window
        print('Perch',edge,x,y)
        assert user.GetWindowThreadProcessId(handle,None)
        pid=a.w.DWORD()
        user.GetWindowThreadProcessId(handle,c.byref(pid))
        assert pid.value==child.pid
        wait(3)
        assert app.y==y,(app.y,y)
        user.SetWindowPos(handle,0,160,365,0,0,0x15)
        wait(.5)
        assert app.activity.window is None
    finally:
        child.terminate()
        child.wait()
    app.stop_fun()
    app.next_fun=0
    app.stroll.rest(time.monotonic(),1)
    app.choices=['ball']
    wait(.3)
    assert app.activity.kind=='ball'
    app.walking.set(False)
    app.set_walk()
    wait(.15)
    assert not app.activity and not app.toy.winfo_ismapped()
    app.quit()
    assert not errors,errors
print('Activities OK')

"""Short desktop activities. Only native window geometry is used."""
import ctypes as c
from ctypes import wintypes as w
import os
import random
from math import sin, cos, pi, hypot
from art import Pixels

user=c.windll.user32
dwm=c.windll.dwmapi


def ledge(hwnd):
    if not user.IsWindowVisible(hwnd) or user.IsIconic(hwnd) or user.IsZoomed(hwnd):
        return
    pid=w.DWORD()
    user.GetWindowThreadProcessId(hwnd,c.byref(pid))
    if pid.value==os.getpid() or user.GetWindowLongW(hwnd,-20)&0x80:
        return
    hidden=w.DWORD()
    dwm.DwmGetWindowAttribute(hwnd,14,c.byref(hidden),4)
    if hidden.value:
        return
    rect=w.RECT()
    if dwm.DwmGetWindowAttribute(hwnd,9,c.byref(rect),c.sizeof(rect)):
        if not user.GetWindowRect(hwnd,c.byref(rect)):
            return
    if rect.bottom-rect.top>=110 and rect.right-rect.left>=204:
        return rect.left,rect.top,rect.right


def perch(bounds,x):
    l,t,r,b=bounds
    found=[]
    @c.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
    def visit(handle,_):
        hwnd=w.HWND(handle)
        edge=ledge(hwnd)
        if edge:
            left,top,right=edge
            a,z=max(l,left),min(r,right-204)
            if a<=z and t<=top-186<b:
                dest=max(a,min(x,z))
                hit=user.WindowFromPoint(w.POINT(dest+102,top+5))
                if user.GetAncestor(hit,2)==handle:
                    found.append((hwnd,edge,dest,top-186))
        return not found
    user.EnumWindows(visit,0)
    return found[0] if found else None


def toy_image(kind,i):
    p=Pixels()
    if kind=='ball':
        p.oval(8,8,7,7,'k')
        p.oval(8,8,6,6,'r')
        p.oval(8,7,5,5,'n')
        angle=i*pi/6
        for d in (-3,0,3):
            a=round((24-d*d)**.5)
            x,y=8-d*sin(angle),8+d*cos(angle)
            u,v=a*cos(angle),a*sin(angle)
            p.line(round(x-u),round(y-v),round(x+u),round(y+v),'q')
        p.box(5,4,7,5,'h')
    else:
        width=round(4+2*cos(i*pi/6))
        for side in (-1,1):
            p.line(8,6,8+3*side,2,'k')
            for size in (width,width-1):
                color='k' if size==width else 'v'
                p.oval(8+side*(width//2+1),6,size//2+int(size==width),2+int(size==width),color)
                p.oval(8+side*(width//2+1),11,max(1,size//2),2 if size==width else 1,'k' if size==width else 'a')
            p.box(8+side*(width//2+1),5,8+side*(width//2+1),6,'h')
        p.box(7,6,9,12,'k')
        p.box(8,7,8,10,'y')
    return p.png(3,False)


class Activity:
    def __init__(self,kind,x,y,bounds,window=None):
        self.kind=kind
        self.window=window
        self.current=x,y
        self.check=0
        self.elapsed=0
        self.last=None
        self.parts=[]
        self.end=(x,y)
        l,t,r,b=bounds
        self.bounds=bounds
        if kind=='window':
            _,_,dest,height=window
            self.add(dest,height,max(.8,hypot(x-dest,y-height)/480),'jump')
            self.add(dest,height,random.uniform(5,10),'idle')
            self.add(dest,b,max(.6,(b-height)/650),'jump')
        elif kind=='rest':
            dest=max(l,min(r,x+(120 if x<(l+r)/2 else -120)))
            self.add(dest,b,hypot(dest-x,b-y)/145,'walk')
            self.add(dest,b,random.uniform(12,24),'snuggle')
        else:
            side=1 if x<(l+r)/2 else -1
            space=r-x if side>0 else x-l
            step=min(175,max(0,(space-120)/3))
            floor=min(b,max(t+100,y))
            for n in range(3):
                dest=x+side*step*(n+1)
                self.add(dest,floor,1.35 if kind=='ball' else 1.75,kind,side)
            self.add(dest,floor,.65,'finish',side)

    def add(self,x,y,duration,action,side=0):
        a,b=self.end
        self.parts.append((a,b,x,y,max(.1,duration),action,side or (1 if x>=a else -1)))
        self.end=x,y

    def sample(self,now,paused=False):
        if self.window and now>=self.check:
            self.check=now+.2
            if ledge(self.window[0])!=self.window[1]:
                self.window=None
                x,y=self.current
                self.parts=[]
                self.end=x,y
                self.elapsed=0
                self.add(x,self.bounds[3],max(.45,(self.bounds[3]-y)/650),'jump')
        if self.last is not None and not paused:
            self.elapsed+=min(.08,now-self.last)
        self.last=now
        while self.parts and self.elapsed>=self.parts[0][4]:
            self.elapsed-=self.parts.pop(0)[4]
        if not self.parts:return
        a,b,cx,cy,duration,action,side=self.parts[0]
        t=self.elapsed/duration
        u=t*t*(3-2*t)
        x=a+(cx-a)*u
        y=b+(cy-b)*u
        mode='right' if side>0 else 'left'
        phase=int(hypot(x-a,y-b)/5)%12
        toy=None
        if action in ('idle','snuggle'):
            mode=action
            phase=int(self.elapsed*3)%12
        elif action=='jump':
            y-=4*t*(1-t)*min(95,abs(b-cy)*.25+35)
            phase=3 if t<.5 else 9
        elif action=='ball':
            roll=1-(1-t)**3
            bounce=42*abs(sin(3*pi*t))*(1-t)
            toy=('ball',int(side*abs(cx-a)*roll/11)%12,
                 a+(cx-a)*roll+102+side*83,y+165-bounce)
            if t<.13 or t>.91:
                mode='swat'+mode
                phase=0
        elif action=='butterfly':
            y-=54*max(0,sin(max(0,t-.56)*pi/.44))
            toy=('butterfly',int(t*48)%12,x+102+side*(100+38*sin(2*pi*t)),
                 b+(cy-b)*u+49+31*cos(4*pi*t))
        elif action=='finish':
            mode='swat'+mode
            phase=0
            if self.kind=='butterfly':
                toy=('butterfly',int(t*18)%12,x+102+side*(100+90*t),y+80-175*t)
            else:
                toy=('ball',int(side*t*9)%12,x+102+side*(83+100*t),y+165-40*sin(pi*t))
        self.current=round(x),max(self.bounds[1],round(y))
        return (*self.current,mode,phase,toy)

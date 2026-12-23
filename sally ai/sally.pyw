"""Sally | Windows desktop companion."""
import ctypes
from ctypes import wintypes
from datetime import datetime
import os
from pathlib import Path
import queue
import random
import threading
from voice import Session, cat_sound, PROFILES, DEFAULT
import time
import tkinter as tk
from tkinter import messagebox
import tkinter.font as tkfont
from functools import lru_cache

from art import sprite, W, H
from stroll import Stroll
from activities import Activity, perch, toy_image
from companion import Memory, LocalError, connect, reply, can_chime, gpu_cards

PLUM='#3d2b50'
PURPLE='#744bb1'
LILAC='#ecdefd'
MUTED='#726680'
PAPER='#faf7ff'
INK='#372e43'
CLOUD='#ffffff'
KEY='#01fe03'
FONT='Segoe UI'
SCALE=3
PW,PH=W*SCALE,H*SCALE


def workarea():
    rect=wintypes.RECT()
    ctypes.windll.user32.SystemParametersInfoW(48,0,ctypes.byref(rect),0)
    return rect.left,rect.top,rect.right,rect.bottom


def clip(x,lo,hi):
    return max(lo,min(x,hi))


def rounded(canvas,x,y,w,h,r,fill):
    canvas.create_polygon(x+r,y, x+w-r,y, x+w,y, x+w,y+r, x+w,y+h-r, x+w,y+h,
                          x+w-r,y+h, x+r,y+h, x,y+h, x,y+h-r, x,y+r, x,y,
                          smooth=True, splinesteps=12, fill=fill, outline='')


@lru_cache(maxsize=150)
def frame(mode,phase):
    return tk.PhotoImage(data=sprite(mode,phase))


@lru_cache(maxsize=24)
def toy_frame(kind,phase):
    source=tk.PhotoImage(data=toy_image(kind,phase))
    img=tk.PhotoImage(width=51,height=51)
    img.tk.call(img,'copy',source,'-from',0,0,51,51)
    return img


class Sally:
    def __init__(self, root, folder, test=False):
        self.root=root
        self.test=test
        folder.mkdir(parents=True,exist_ok=True)
        self.mem=Memory(folder/'sally.sqlite3')
        self.q=queue.Queue()
        self.audio_events=queue.Queue()
        self.session=None
        self.speaking=False
        self.effects=tk.BooleanVar(value=self.mem.get('cat_sounds',False))
        self.effect_stop=threading.Event()
        self.busy=False
        self.ready=False
        self.problem=None
        self.epoch=0
        self.drag=None
        self.speech_timer=None
        self.mode='idle'
        self.mode_until=0
        self.last=time.monotonic()
        self.stroll=Stroll(self.last)
        self.walking=tk.BooleanVar(value=self.mem.get('walk',True))
        self.activity=None
        self.next_fun=self.last+random.uniform(12,22)
        self.choices=[]
        self.hovering=False
        self.blink=self.last+3
        self.sleeping=False
        self.interval=tk.IntVar(value=self.mem.get('company_interval',0))
        self.pin=tk.BooleanVar(value=self.mem.get('pin',True))
        self.left,self.top,self.right,self.bottom=workarea()
        self.x,self.y=self.mem.get('pos',[self.right-PW-28,self.bottom-PH-12])
        self.cw=404
        self.ch=min(580,self.bottom-self.top-26)
        self.root.title('Sally  •  companhia local')
        self.root.configure(bg=PAPER)
        self.root.resizable(False,False)
        self.root.protocol('WM_DELETE_WINDOW',self.hide)
        self.icon=tk.PhotoImage(data=sprite('idle',0,1,True))
        self.root.iconphoto(True,self.icon)
        self.menu=tk.Menu(root,tearoff=False,font=(FONT,-14))
        self.menu.add_command(label='Conversar com a Sally',command=self.open)
        self.menu.add_command(label='Carinho',command=lambda:self.act('pet'))
        self.menu.add_command(label='Brincar',command=lambda:self.act('play'))
        games=tk.Menu(self.menu,tearoff=False,font=(FONT,-14))
        for key,label in [('ball','Jogar bolinha'),('butterfly','Perseguir borboleta'),
                          ('window','Subir numa janela'),('rest','Deitar na barra de tarefas')]:
            games.add_command(label=label,command=lambda k=key:self.start_fun(k))
        self.menu.add_cascade(label='Aventuras',menu=games)
        self.menu.add_command(label='Dar um petisco',command=lambda:self.act('food'))
        self.menu.add_command(label='Cochilar / acordar',command=self.nap)
        self.menu.add_separator()
        self.menu.add_checkbutton(label='Passear pela área de trabalho',variable=self.walking,
                                  command=self.set_walk)
        periods=tk.Menu(self.menu,tearoff=False,font=(FONT,-14))
        for value in (15,30,45,60,120,0):
            periods.add_radiobutton(label=f'A cada {value} min' if value else 'Só quando eu chamar',
                variable=self.interval,value=value,command=self.set_interval)
        self.menu.add_cascade(label='Puxar assunto',menu=periods)
        self.menu.add_checkbutton(label='Gatinha sempre à frente',variable=self.pin,command=self.pin_pet)
        self.gpu=tk.StringVar(value=self.mem.get('gpu',''))
        self.device='Automático'
        self.cards=tk.Menu(self.menu,tearoff=False,font=(FONT,-14),postcommand=self.card_options)
        self.menu.add_cascade(label='Placa de vídeo',menu=self.cards)
        profile=self.mem.get('voice_profile',DEFAULT)
        self.profile=tk.StringVar(value=profile if profile in PROFILES else DEFAULT)
        voices=tk.Menu(self.menu,tearoff=False,font=(FONT,-14))
        for key,label in PROFILES.items():
            voices.add_radiobutton(label=label,variable=self.profile,value=key,
                                   command=self.choose_voice)
        voices.add_separator()
        voices.add_command(label='Ouvir prévia',command=lambda:self.start_voice(False,preview=True))
        self.menu.add_cascade(label='Voz da Sally',menu=voices)
        self.menu.add_checkbutton(label='Miados e ronronados',variable=self.effects,
                                  command=self.set_effects)
        self.menu.add_command(label='Reconectar ao LM Studio',command=self.reconnect)
        self.menu.add_command(label='Limpar conversa…',command=self.forget)
        self.menu.add_separator()
        self.menu.add_command(label='Sair da Sally',command=self.quit)
        self.pet=tk.Toplevel(root)
        self.pet.overrideredirect(True)
        self.pet.configure(bg=KEY)
        self.pet.wm_attributes('-transparentcolor',KEY)
        self.pet.wm_attributes('-topmost',self.pin.get())
        self.cat=tk.Label(self.pet,bg=KEY,bd=0,highlightthickness=0,cursor='hand2')
        self.cat.pack(fill='both',expand=True)
        self.cat.bind('<ButtonPress-1>',self.start_drag)
        self.cat.bind('<B1-Motion>',self.move_drag)
        self.cat.bind('<ButtonRelease-1>',self.end_drag)
        self.cat.bind('<Button-3>',self.popup)
        self.cat.bind('<Enter>',lambda e:self.hover(True))
        self.cat.bind('<Leave>',lambda e:self.hover(False))
        self.toy=tk.Toplevel(root)
        self.toy.withdraw()
        self.toy.overrideredirect(True)
        self.toy.attributes('-transparentcolor',KEY,'-topmost',self.pin.get())
        self.prop=tk.Label(self.toy,bg=KEY,bd=0,highlightthickness=0)
        self.prop.pack()
        self.toy.update_idletasks()
        user=ctypes.windll.user32
        handle=user.GetParent(self.toy.winfo_id())
        # Transparent to mouse clicks, never take keyboard focus.
        user.SetWindowLongW(handle,-20,user.GetWindowLongW(handle,-20)|0x08080020)
        self.bubble=tk.Toplevel(root)
        self.bubble.withdraw()
        self.bubble.overrideredirect(True)
        self.bubble.configure(bg=PURPLE)
        self.bubble.attributes('-topmost',self.pin.get())
        self.say=tk.Label(self.bubble,wraplength=238,justify='left',bg=CLOUD,fg=PLUM,
                          font=(FONT,-14),padx=13,pady=10,cursor='hand2')
        self.say.pack(padx=2,pady=2)
        self.say.bind('<Button-1>',lambda e:self.open())
        self.say.bind('<Button-3>',self.popup)
        self.move_to(self.x,self.y)
        self.build_chat()
        self.render_history()
        self.refresh_note()
        self.animate('wave',2)
        self.tick()
        self.root.after(100,self.drain)
        self.root.after(10000,self.routine)
        if self.mem.get('welcome',True):
            self.open()
            self.mem.set('welcome',False)
        else:
            self.hide()

        if not test:self.reconnect()

    def build_chat(self):
        def btn(parent, text, cmd, bg=CLOUD, fg=PLUM, size=13):
            return tk.Button(parent,text=text,command=cmd,bg=bg,fg=fg,activebackground=LILAC,
                activeforeground=PLUM,disabledforeground='#c7bada',bd=0,cursor='hand2',
                font=(FONT,-size,'bold'),padx=8,pady=7,relief='flat',highlightthickness=0)
        head=tk.Frame(self.root,bg=PLUM,height=78)
        head.pack(fill='x')
        head.pack_propagate(False)
        tk.Label(head,image=self.icon,bg=PLUM).pack(side='left',padx=(9,6))
        self.more=btn(head,'•••',lambda:self.menu.tk_popup(self.more.winfo_rootx()-180,
                      self.more.winfo_rooty()+32),bg=PLUM,fg=LILAC,size=17)
        self.more.pack(side='right',padx=8)
        title=tk.Frame(head,bg=PLUM)
        title.pack(side='left',fill='both',expand=True,pady=11)
        tk.Label(title,text='Sally',font=(FONT,-25,'bold'),fg=CLOUD,bg=PLUM).pack(anchor='w')
        self.status=tk.Label(title,text='Conectando ao LM Studio…',fg=LILAC,bg=PLUM,
                             font=(FONT,-12))
        self.status.pack(anchor='w')
        foot=tk.Frame(self.root,bg=PAPER)
        foot.pack(side='bottom',fill='x',padx=12,pady=(0,10))
        self.note=tk.Label(foot,bg=PAPER,fg=MUTED,font=(FONT,-12),wraplength=375,justify='left')
        self.note.pack(anchor='w',pady=4)
        self.walkbtn=tk.Checkbutton(foot,text='Passear quando o chat estiver fechado',variable=self.walking,
            command=self.set_walk,fg=PLUM,bg=PAPER,activebackground=PAPER,selectcolor=LILAC,
            font=(FONT,-13),cursor='hand2',highlightthickness=0)
        self.walkbtn.pack(anchor='w',pady=(0,5))
        actions=tk.Frame(foot,bg=PAPER)
        actions.pack(fill='x',pady=(1,9))
        for mode,label in [('pet','Carinho'),('play','Brincar'),('food','Petisco'),('sleep','Cochilo')]:
            b=btn(actions,label,self.nap if mode=='sleep' else lambda m=mode:self.act(m),LILAC,PURPLE)
            b.pack(side='left',expand=True,fill='x',padx=2)
            if mode=='sleep':self.sleepbtn=b
        bar=tk.Frame(foot,bg=CLOUD,highlightbackground='#ddd0ec',highlightthickness=1)
        bar.pack(fill='x')
        self.sendbtn=btn(bar,'Enviar',self.send,PURPLE,CLOUD)
        self.sendbtn.pack(side='right',padx=4,pady=4)
        self.entry=tk.Entry(bar,font=(FONT,-15),bg=CLOUD,fg=INK,insertbackground=PURPLE,relief='flat')
        self.entry.pack(side='left',fill='x',expand=True,padx=10)
        self.entry.bind('<Return>',lambda e:self.send())
        picker=tk.Frame(foot,bg=PAPER)
        picker.pack(fill='x',pady=(7,0),padx=2)
        tk.Label(picker,text='Voz',bg=PAPER,fg=PLUM,font=(FONT,-13,'bold')).pack(side='left')
        self.previewbtn=btn(picker,'Ouvir prévia',lambda:self.start_voice(False,preview=True),
                            CLOUD,PURPLE)
        self.previewbtn.pack(side='right')
        self.voice_picker=tk.Menubutton(picker,text=PROFILES[self.profile.get()],anchor='w',
            indicatoron=True,relief='flat',bg=LILAC,fg=PURPLE,activebackground=CLOUD,
            activeforeground=PLUM,font=(FONT,-13,'bold'),cursor='hand2',padx=9,takefocus=True)
        self.voice_picker.pack(side='left',expand=True,fill='both',padx=7)
        self.voice_options=tk.Menu(self.voice_picker,tearoff=False,font=(FONT,-14))
        for key,label in PROFILES.items():
            self.voice_options.add_radiobutton(label=label,variable=self.profile,value=key,
                                               command=self.choose_voice)
        self.voice_picker.configure(menu=self.voice_options)
        audio=tk.Frame(foot,bg=PAPER)
        audio.pack(fill='x',pady=(6,0))
        self.talkbtn=btn(audio,'Falar',lambda:self.start_voice(False),LILAC,PURPLE)
        self.freebtn=btn(audio,'Conversa livre',lambda:self.start_voice(True),LILAC,PURPLE)
        self.stopbtn=btn(audio,'Parar áudio',self.stop_voice,PURPLE,CLOUD)
        for button in (self.talkbtn,self.freebtn,self.stopbtn):
            button.pack(side='left',expand=True,fill='x',padx=2)
        self.audio_label=tk.Label(foot,bg=PAPER,fg=PURPLE,font=(FONT,-12,'bold'),
                                  wraplength=370,justify='left')
        self.audio_label.pack(anchor='w',pady=(2,0))
        self.voice_controls()
        self.root.bind('<Unmap>',lambda e:self.stop_voice() if e.widget==self.root else None)
        self.log=tk.Canvas(self.root,bg=PAPER,highlightthickness=0,bd=0)
        self.log.pack(expand=True,fill='both')
        self.log.bind('<MouseWheel>',lambda e:self.log.yview_scroll(-int(e.delta/120)*2,'units'))
        self.root.bind('<Escape>',lambda e:self.hide())
        self.font=tkfont.Font(family=FONT,size=-15)
        self.root.geometry(f'{self.cw}x{self.ch}')

    def set_effects(self):
        self.effect_stop.set()
        self.mem.set('cat_sounds',self.effects.get())

    def voice_controls(self):
        active=self.session is not None
        for button in (self.talkbtn,self.freebtn,self.previewbtn):
            button.configure(state='disabled' if active or self.busy else 'normal')
        self.stopbtn.configure(state='normal' if active else 'disabled')
        self.entry.configure(state='disabled' if active else 'normal')
        self.sendbtn.configure(state='disabled' if active or self.busy else 'normal')

    def choose_voice(self):
        self.voice_picker.configure(text=PROFILES[self.profile.get()])
        self.mem.set('voice_profile',self.profile.get())
        self.stop_voice()

    def start_voice(self,continuous,preview=False):
        if self.busy or self.session:return
        if preview:self.open()
        elif not self.ready:
            self.reconnect()
            return
        if self.sleeping:self.nap()
        self.effect_stop.set()
        self.session=Session(continuous,self.audio_events,self.profile.get(),preview)
        self.audio_label.configure(text='Preparando voz local…',fg=PURPLE)
        self.voice_controls()
        threading.Thread(target=self.session.run,daemon=True).start()

    def stop_voice(self):
        self.effect_stop.set()
        if self.session:
            self.session.cancel()
            self.speaking=False
            self.audio_label.configure(text='Encerrando áudio…')

    def voice_events(self):
        while True:
            try:
                session,kind,data=self.audio_events.get_nowait()
            except queue.Empty:
                return
            if session is not self.session:continue
            if kind=='done':
                self.session=None
                self.speaking=False
                self.voice_controls()
                if session.stop.is_set() or not session.failed:
                    self.audio_label.configure(text='')
                continue
            if session.stop.is_set():continue
            self.speaking=kind=='speaking'
            if kind=='question':
                self.ask(data,'voice')
            if kind=='error':
                session.failed=True
            label={'listening':'● Microfone ligado · '+('Conversa livre' if session.continuous else 'Fale e faça uma pausa'),
                   'processing':'Transcrevendo…','question':'Pensando…','preparing':'Preparando resposta…',
                   'speaking':'Sally está falando…','error':data}[kind]
            self.audio_label.configure(text=label,fg='#a72d49' if kind in ('listening','error') else PURPLE)

    def render_history(self):
        self.log.delete('all')
        self.bottom_y=14
        history=self.mem.history()
        if not history:
            self.append('assistant','Oi! Sou a Sally, sua companhia de patinhas. Vou passear por aqui. Quando quiser conversar, é só clicar em mim. Como quer que eu te chame?')
        for role,line in history[-40:]:
            self.append(role,line)
        self.root.after_idle(lambda:self.log.yview_moveto(1))

    def append(self,role,line):
        user=role=='user'
        y=self.bottom_y
        item=self.log.create_text(0,0,text=line,width=282,font=self.font,anchor='nw',
                                 fill=CLOUD if user else INK)
        x0,y0,x1,y1=self.log.bbox(item)
        w,h=x1-x0+26,y1-y0+19
        x=self.cw-w-14 if user else 14
        rounded(self.log,x,y,w,h,14,PURPLE if user else '#eee5f9')
        self.log.coords(item,x+13,y+9)
        self.log.tag_raise(item)
        self.bottom_y+=h+10
        self.log.configure(scrollregion=(0,0,self.cw,self.bottom_y),yscrollincrement=12)
        self.log.yview_moveto(1)
        if len(self.log.find_all())>260:self.render_history()

    def refresh_note(self):
        self.sleepbtn.configure(text='Acordar' if self.sleeping else 'Cochilo')
        if self.problem:
            text=self.problem
        elif self.sleeping:
            text='Cochilando… Uma mensagem também me acorda.'
        elif self.interval.get():
            text=f'Puxa assunto após {self.interval.get()} min de silêncio, das 8h às 22h'
        else:
            text='Estou por aqui quando quiser conversar.'
        self.note.configure(text=text)

    def hover(self,over):
        self.hovering=over
        self.stroll.rest(time.monotonic(),2)

    def set_walk(self):
        self.stop_fun()
        self.mem.set('walk',self.walking.get())
        self.mem.set('pos',[self.x,self.y])
        self.stroll.rest(time.monotonic(),1)

    def walk_bounds(self):
        return (self.left,self.top,max(self.left,self.right-PW),max(self.top,self.bottom-PH))

    def move_to(self,x,y):
        self.x=clip(x,self.left,self.right-PW)
        self.y=clip(y,self.top,self.bottom-PH)
        self.pet.geometry(f'{PW}x{PH}+{self.x}+{self.y}')

    def start_drag(self,e):
        if self.activity:self.stop_fun()
        self.stroll.rest(time.monotonic(),3)
        self.drag=(e.x_root,e.y_root,self.x,self.y)
        self.bubble.withdraw()

    def move_drag(self,e):
        if self.drag:
            x,y,px,py=self.drag
            self.move_to(px+e.x_root-x,py+e.y_root-y)

    def end_drag(self,e):
        if not self.drag:return
        x,y,_,_=self.drag
        self.drag=None
        if abs(e.x_root-x)+abs(e.y_root-y)<6:
            self.animate('pet',1.4)
            self.open()
        else:
            self.stroll.rest(time.monotonic(),8)
            self.mem.set('pos',[self.x,self.y])

    def popup(self,e):
        self.menu.tk_popup(e.x_root,e.y_root)

    def open(self):
        if self.activity:self.stop_fun()
        self.bubble.withdraw()
        x=self.x-self.cw-10 if self.x-self.left>self.cw+10 else self.x+PW+10
        y=clip(self.y+PH-self.ch-35,self.top,self.bottom-self.ch-36)
        self.root.geometry(f'{self.cw}x{self.ch}+{clip(x,self.left,self.right-self.cw-16)}+{y}')
        self.root.deiconify()
        self.root.lift()
        self.entry.focus_set()
        self.log.yview_moveto(1)

    def hide(self):
        self.stop_voice()
        self.root.withdraw()
        self.stroll.rest(time.monotonic(),2.5)

    def speak(self,line):
        if self.root.state()=='normal':return
        self.say.configure(text=line if len(line)<=132 else line[:128].rsplit(' ',1)[0]+'…')
        self.bubble.update_idletasks()
        w,h=self.bubble.winfo_reqwidth(),self.bubble.winfo_reqheight()
        x=clip(self.x+(PW-w)//2,self.left,self.right-w)
        y=self.y-h if self.y-h>=self.top else min(self.bottom-h,self.y+PH)
        self.bubble.geometry(f'+{x}+{y}')
        self.bubble.deiconify()
        if self.speech_timer:self.root.after_cancel(self.speech_timer)
        self.speech_timer=self.root.after(13000,self.bubble.withdraw)

    def pin_pet(self):
        for w in (self.pet,self.bubble,self.toy):w.attributes('-topmost',self.pin.get())
        self.mem.set('pin',self.pin.get())

    def set_interval(self):
        self.last=time.monotonic()
        self.mem.set('company_interval',self.interval.get())
        self.refresh_note()
        if not self.interval.get():self.bubble.withdraw()

    def animate(self,mode,seconds):
        self.mode=mode
        self.mode_until=time.monotonic()+seconds
        if mode!='blink':self.stroll.rest(self.mode_until,1)

    def stop_fun(self):
        self.activity=None
        self.toy.withdraw()
        now=time.monotonic()
        self.next_fun=now+random.uniform(35,75)
        self.stroll.rest(now,3)

    def start_fun(self,kind,auto=False):
        self.stop_fun()
        self.left,self.top,self.right,self.bottom=workarea()
        self.move_to(self.x,self.y)
        bounds=self.walk_bounds()
        window=perch(bounds,self.x) if kind=='window' else None
        if kind=='window' and not window:
            if not auto:
                self.speak('Deixe uma janela menor com espaço para mim acima dela e tente de novo!')
            return
        if not auto:
            self.bubble.withdraw()
            if self.root.state()=='normal':self.hide()
            self.sleeping=False
            self.refresh_note()
        self.mode_until=0
        self.activity=Activity(kind,self.x,self.y,bounds,window)

    def show_fun(self,now):
        sample=self.activity.sample(now,self.hovering or self.menu.winfo_ismapped())
        if not sample:
            self.stop_fun()
            return False
        x,y,mode,phase,toy=sample
        self.move_to(x,y)
        self.cat.configure(image=frame(mode,phase))
        if toy:
            kind,i,a,b=toy
            a=clip(round(a)-25,self.left,self.right-51)
            b=clip(round(b)-25,self.top,self.bottom-51)
            self.prop.configure(image=toy_frame(kind,i))
            self.toy.geometry(f'51x51+{a}+{b}')
            if not self.toy.winfo_ismapped():self.toy.deiconify()
        else:
            self.toy.withdraw()
        self.root.after(32 if mode not in ('idle','snuggle') else 125,self.tick)
        return True

    def tick(self):
        now=time.monotonic()
        mode='sleep' if self.sleeping else self.mode if now<self.mode_until else 'idle'
        if self.speaking:mode='talk'
        blocked=(self.sleeping or self.drag or self.hovering or not self.walking.get()
                 or self.root.state()=='normal' or self.bubble.winfo_ismapped()
                 or self.menu.winfo_ismapped() or self.busy and self.mode=='talk')
        if self.activity and (self.sleeping or self.drag or self.root.state()=='normal'
                              or self.bubble.winfo_ismapped() or mode!='idle'):
            self.stop_fun()
        if not blocked and mode=='idle' and now>=self.next_fun and not self.activity and not self.stroll.path:
            if not self.choices:
                self.choices=['ball','butterfly','window','rest']
                random.shuffle(self.choices)
            self.start_fun(self.choices.pop(),auto=True)
        if self.activity and self.show_fun(now):return
        if blocked and self.stroll.path:
            self.stroll.rest(now,2)
        if not blocked and mode=='idle':
            step=self.stroll.step(now,self.x,self.y,self.walk_bounds())
            if step:
                x,y,direction,phase=step
                self.move_to(x,y)
                self.cat.configure(image=frame(direction,phase))
                self.root.after(32,self.tick)
                return
        if mode=='idle' and now>self.blink:
            self.blink=now+random.uniform(2.8,6.5)
            self.animate('blink',.18)
            mode='blink'
        speed=13 if mode in ('play','talk','wave','pet') else 5 if mode=='food' else 3
        self.cat.configure(image=frame(mode,int(now*speed)%12))
        self.root.after(75 if speed>5 else 140,self.tick)

    def nap(self):
        self.stop_voice()
        self.last=time.monotonic()
        self.sleeping=not self.sleeping
        self.refresh_note()
        self.bubble.withdraw()
        if not self.sleeping:self.animate('wave',1.8)

    def act(self,mode):
        if self.session:
            self.animate(mode,4)
            return
        if self.effects.get():
            self.effect_stop.set()
            self.effect_stop=threading.Event()
            threading.Thread(target=cat_sound,args=(mode,self.effect_stop),daemon=True).start()
        if self.sleeping:self.nap()
        self.last=time.monotonic()
        self.animate(mode,4)
        self.refresh_note()
        events={'pet':'Você recebeu um carinho atrás da orelha.',
                'food':'Você recebeu um petisco.',
                'play':'Brincaram de bolinha de lã com você.'}
        if not self.busy and self.ready:
            self.ask('[Evento da Sally] '+events[mode]+' Reaja em uma frase breve.',mode)
        else:
            self.note.configure(text={'pet':'Prrrr…','food':'Nhac!','play':'Peguei a bolinha!'}[mode])
            if not self.ready:self.speak(self.note.cget('text'))

    def routine(self):
        now=time.monotonic()
        bounds=workarea()
        if bounds!=(self.left,self.top,self.right,self.bottom):
            self.left,self.top,self.right,self.bottom=bounds
            self.stroll.rest(now,2)
            self.move_to(self.x,self.y)
        if not self.sleeping:
            if not self.session and self.ready and can_chime(self.interval.get(),now-self.last,self.sleeping,
                                         self.busy or bool(self.entry.get().strip()) or bool(self.drag),
                                         datetime.now().hour):
                self.last=now
                self.animate('wave',3)
                topic=random.choice(['uma curiosidade de gata','uma pausa para se espreguiçar',
                    'uma brincadeira imaginária com uma caixa','uma lembrança da conversa, se houver',
                    'uma pequena história engraçada de duas frases'])
                self.ask('[Evento da Sally] Puxe assunto espontaneamente sobre '+topic+
                         '. Seja breve, varie e não cobre resposta.','auto')
            elif not self.stroll.path and now-self.last>45 and not self.busy and random.random()<.12:
                self.animate(random.choice(['wave','play']),2.5)
        self.refresh_note()
        self.root.after(10000,self.routine)

    def work(self,task,kind):
        self.busy=True
        self.voice_controls()
        token=self.epoch
        def worker():
            try:
                self.q.put((token,kind,task(),None))
            except LocalError as exc:
                self.q.put((token,kind,None,str(exc)))
            except Exception as exc:
                self.q.put((token,kind,None,'Conexão local indisponível ('+type(exc).__name__+').'))
        threading.Thread(target=worker,daemon=True).start()

    def card_options(self):
        self.cards.delete(0,'end')
        choices={'':'Automático (LM Studio)', **gpu_cards()}
        if self.gpu.get() not in choices:
            choices[self.gpu.get()]='Placa anterior indisponível'
        for uid,name in choices.items():
            if uid and list(choices.values()).count(name)>1:
                name+=f' ({uid[-6:]})'
            self.cards.add_radiobutton(label=name,value=uid,variable=self.gpu,
                state='disabled' if self.busy else 'normal',command=self.choose_card)

    def choose_card(self):
        self.stop_voice()
        self.mem.set('gpu',self.gpu.get())
        self.reconnect()

    def reconnect(self):
        if self.busy:return
        self.stop_voice()
        self.status.configure(text='Conectando ao LM Studio…',fg=LILAC)
        gpu=self.gpu.get()
        self.work(lambda:connect(gpu=gpu),'connect')

    def send(self):
        if self.session:return
        line=self.entry.get().strip()
        if self.busy:return
        if not self.ready:
            self.reconnect()
            return
        if not line:return
        if len(line)>1200:
            self.note.configure(text='Envie até 1.200 caracteres por mensagem.')
            return
        if self.sleeping:self.nap()
        self.last=time.monotonic()
        self.entry.delete(0,'end')
        self.ask(line,'chat')

    def ask(self,prompt,kind):
        history=self.mem.history()
        if kind in ('chat','voice'):
            self.mem.add('user',prompt)
            self.append('user',prompt)
        self.status.configure(text='Sally está pensando…',fg=LILAC)
        state='Você está fazendo companhia na área de trabalho.'
        gpu=self.gpu.get()
        self.work(lambda:reply(history,prompt,state,gpu),kind)

    def drain(self):
        self.voice_events()
        try:
            token,kind,text,error=self.q.get_nowait()
        except queue.Empty:
            self.root.after(90,self.drain)
            return
        self.busy=False
        self.ready=not error
        self.problem=error
        self.sendbtn.configure(text='Enviar' if self.ready else 'Reconectar')
        self.voice_controls()
        if kind=='voice' and self.session:
            if error or token!=self.epoch:self.stop_voice()
            else:self.session.answers.put(text)
        if error:
            self.status.configure(text='●  IA desconectada',fg='#ffb6be')
            self.note.configure(text=error)
            if token==self.epoch and not self.sleeping:self.speak(error)
        else:
            if kind=='connect':
                self.device=text
                text=None
            self.status.configure(text=f'●  Qwen3 4B   ·   {self.device}   ·   local',fg='#aff4cf')
            if token==self.epoch and text and not (kind=='auto' and (not self.interval.get() or self.sleeping)):
                self.mem.add('assistant',text)
                self.append('assistant',text)
                if kind in ('auto','chat'):self.animate('talk',2.7)
                if not self.sleeping:self.speak(text)
                self.last=time.monotonic()
            elif kind=='connect':self.refresh_note()
        self.root.after(90,self.drain)

    def forget(self):
        self.stop_voice()
        if messagebox.askyesno('Sally','Apagar o histórico local desta conversa?',parent=self.root):
            self.epoch+=1
            self.mem.forget()
            self.bubble.withdraw()
            self.render_history()

    def quit(self):
        self.stop_voice()
        self.mem.set('pos',[self.x,self.y])
        self.mem.db.close()
        self.root.destroy()


def main():
    ctypes.windll.user32.SetProcessDPIAware()
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.CreateMutexW.restype=wintypes.HANDLE
    mutex=kernel.CreateMutexW(None,False,'Local\\SallyPetDesktopV1')
    if mutex and ctypes.get_last_error()==183:
        ctypes.windll.user32.MessageBoxW(0,'A Sally já está aberta. Clique na gatinha para conversar.','Sally',64)
        return
    root=tk.Tk()
    root.withdraw()
    Sally(root,Path(os.environ['LOCALAPPDATA'])/'SallyPet')
    root.mainloop()


if __name__=='__main__':
    main()

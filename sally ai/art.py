"""Sally — original layered pixel sprite. No external assets or packages."""
import math
import struct
import zlib
from functools import lru_cache

W, H = 68, 64
palette = dict(
    D="392730", C="563939", B="795347", A="aa7d64", S="cda78c",
    I="5098c5", J="80cbfa", L="d5f6ff", N="141423", P="a26a66",
    k="261c29", d="514055", g="716077", l="928294", w="fff1d8", s="e4c9ae",
    c="ffdba3", o="ee9446", b="bf6033", p="fa9a9f", r="ce6077", h="fffdf6",
    v="ad78eb", u="7145a5", a="ddb7ff", t="52b0a2", m="a4f0c7", y="ffcd54",
    f="8d526f", n="e879ab", z="443950", e="805438", j="ffb476", q="fecccd")
RGB = {i: bytes.fromhex(v) for i, v in palette.items()}
KEY = bytes.fromhex("01fe03")


class Pixels:
    def __init__(self):
        self.grid = [[' ']*W for _ in range(H)]

    def box(self, x, y, a, b, color):
        x, a = max(0, x), min(W-1, a)
        if x <= a:
            for row in range(max(0, y), min(H, b+1)):
                self.grid[row][x:a+1] = [color]*(a+1-x)

    def oval(self, x, y, rx, ry, color):
        for j in range(-ry, ry+1):
            dx = int((rx+.45)*math.sqrt(1-(j/(ry+.35))**2))
            self.box(x-dx, y+j, x+dx, y+j, color)

    def stamp(self, x, y, rows):
        for j, row in enumerate(rows):
            for i, color in enumerate(row):
                if color != '.' and 0 <= x+i < W and 0 <= y+j < H:
                    self.grid[y+j][x+i] = color

    def line(self, x, y, a, b, color, width=1):
        steps = max(abs(a-x), abs(b-y), 1)
        for i in range(steps+1):
            px, py = round(x+(a-x)*i/steps), round(y+(b-y)*i/steps)
            self.box(px, py, px+width-1, py+width-1, color)

    def png(self, scale, transparent=True):
        def chunk(name, data):
            return struct.pack('>I', len(data))+name+data+struct.pack('>I', zlib.crc32(name+data))
        colors = {i: (v+b'\xff')*scale for i, v in RGB.items()}
        colors[' '] = (b'\0'*4 if transparent else KEY+b'\xff')*scale
        rows = b''.join((b'\0'+b''.join(colors[c] for c in row))*scale for row in self.grid)
        return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', struct.pack('>IIBBBBB', W*scale,H*scale,8,6,0,0,0))
                +chunk(b'IDAT', zlib.compress(rows, 2))+chunk(b'IEND',b''))


HEART = ['.rr..rr.', 'rqqrrppr','rppppppr','rppppppr','.rppppr.','..rppr..','...rr...']
EAR = [
    '..kkk.........',
    '.kCDkk........',
    '.kCCDDkk......',
    'kDDBCCDDk.....',
    'kDCBPBCDDk....',
    'kDCBPPBCDDk...',
    'kDCBPPPBCDDk..',
    'kDDBPPPPBCDDk.',
    'kDDCBPPPPCDDkk',
    'kDDCBPPBBCDDAA',
    '.kDDCBBCCDAASS',
    '.kDDDCCCAASSww',
    '.kDDDDCAASwwww',
    '..kDDCASwwwwww',
    '..kDCASwwwwwww',
    '...kkSwwwwwwww',
]
EYE = [
    '..kkkkk..',
    '.kIIJJJk.',
    'kJhhNNIJk',
    'kJhhNNNJk',
    'kLINNNIJk',
    'kLJINIJLk',
    '.kLLJJLk.',
    '..kkkkk..',
]
BOW = ['..uuu......uuu..','.uaavuu..uuvvau.','uahaavuuuuvaaavu','uaaavvvaavvvaavu',
       'uavvvuvaavuvvvvu','uvvuuuvvvvuuuvvu','uvvvauuuuuaavvvu','.uvvaau..uaavvu.',
       '..uuuu....uuuu..']


def face(p, x, y, phase, *, profile=False, closed=False, happy=False, mouth=False):
    # The mask is lighter on the cheeks and narrow along the nose.
    radius = 17 if profile else 19
    center = x + (4 if profile else 0)
    for side in (-1, 1):
        ear = EAR if side < 0 else [row[::-1] for row in EAR]
        offset = -radius if side < 0 else radius-13
        p.stamp(x+offset, y-23+int(phase==7 and side<0), ear)
    p.oval(x,y,radius,15,'k')
    p.oval(x,y,radius-2,13,'s')
    p.oval(x,y-2,radius-2,11,'w')
    p.oval(x,y-9,8,3,'h')
    gap = 6 if profile else 8
    for side in (-1,1):
        px = center + side*gap
        p.oval(px,y+1,5 if profile and side>0 else 8,8,'S')
        p.oval(px,y+1,5 if profile else 7,7,'A')
        p.oval(px,y,5 if profile else 6,6,'B')
        p.oval(px,y,5,5,'C')
        p.line(x+side*12,y+5,x+side*(radius+3 if profile else radius+4),y+3,'s')
        p.line(x+side*12,y+6,x+side*(radius+2),y+8,'s')
    p.oval(center,y+2,8,10,'A')
    p.oval(center,y+2,7,9,'B')
    p.oval(center,y+2,5,9,'C')
    p.oval(center,y+2,3,8,'D')
    p.oval(center,y+6,6,4,'C')
    p.oval(center,y+3,3,3,'D')
    for side in (-1,1):
        px = center + side*gap
        if closed:
            dy = -2 if happy else 2
            p.line(px-3,y,px,y+dy,'k',2)
            p.line(px,y+dy,px+3,y,'k',2)
        else:
            p.stamp(px-4,y-4,EYE)
    p.stamp(center-4,y+3,['..NNNNN..','...NNN...','....N....','N..N.N..N','.NN...NN.'])
    if mouth:
        p.stamp(center-2,y+7,['NNNNN','NrrrN','.NpN.','..N..'])


def walking(p, phase, left, swat=False):
    """Side view. Each planted paw moves back at the speed of the ground."""
    theta = phase*math.pi/6
    bob = round(math.cos(2*theta))
    # Arched tail. The tip follows the base with a small delay.
    points = [(20,40+bob),(14,38+bob),(10,34),(8,28),
              (8+round(2*math.sin(theta)),22),
              (11+round(3*math.sin(theta-.5)),17),
              (16+round(3*math.sin(theta-1)),16)]
    for width in (5,3):
        for j,((x,y),(u,v)) in enumerate(zip(points,points[1:])):
            for i in range(5):
                p.oval(round(x+(u-x)*i/5),round(y+(v-y)*i/5),
                       width,width,'k' if width==5 else 'BCDDDC'[j])

    def leg(x, offset, front, far):
        t=((phase+offset)%12)/12
        # Long contact phase, then a short lifted recovery.
        travel=1-2*t/.6 if t<.6 else -math.cos((t-.6)*math.pi/.4)
        lift=0 if t<.6 else round(4*math.sin((t-.6)*math.pi/.4))
        foot=x+round(6*travel)
        ground=57-lift-int(far)
        knee=round(.5*(foot+x))+(2 if front else -2)
        for size in (5,3):
            shade='k' if size==5 else 's' if far else 'w'
            for i in range(13):
                dx=x+(knee-x)*i/6 if i<6 else knee+(foot-knee)*(i-6)/6
                p.oval(round(dx),round(ground-(12-i)*(ground-43-bob)/12),
                       size,size-1,shade if size==5 or i<6 else "A" if i<9 else "C")
            p.oval(foot+1,ground,size+1,size-1,"k" if size==5 else "D")
        p.box(foot+2,ground+1,foot+2,ground+2,'B')

    leg(23,6,False,True)
    leg(42,9,True,True)
    p.oval(32,41+bob,21,12,'k')
    p.oval(32,41+bob,19,10,'s')
    p.oval(32,40+bob,19,9,'w')
    p.oval(26,36+bob,13,5,'s')
    p.oval(25,35+bob,9,3,'S')
    leg(21,0,False,False)
    if swat:
        for width,color in [(5,'k'),(3,'w')]:
            for i in range(17):
                p.oval(42+i,44+round(i*.69),width,width-1,color if width==5 or i<10 else 'C')
            p.oval(59,55,width+1,width,'k' if width==5 else 'D')
        p.box(60,56,60,58,'B')
    else:
        leg(42,3,True,False)
    p.oval(21,43+bob,7,6,'s')
    p.oval(42,43+bob,7,6,'w')
    face(p,46,28+bob,phase,profile=True)
    p.stamp(42,39+bob,BOW)
    if left:
        for row in p.grid:
            row.reverse()



@lru_cache(maxsize=180)
def sprite(mode, phase, scale=3, transparent=False):
    p = Pixels()
    if mode in ('left','right','swatleft','swatright'):
        walking(p,phase,mode.endswith('left'),mode.startswith('swat'))
        return p.png(scale,transparent)
    wave = math.sin(phase*math.pi/6)
    nap, play = mode in ('sleep','snuggle'), mode=='play'
    cheer, eating = mode=='pet', mode=='food'
    bounce = round(abs(wave)*5) if play else 0
    rise = int(wave>.3) + bounce
    x = 30 + (round(wave*3) if play else 0)
    y = 29-rise+(12 if nap else 4 if eating and wave>0 else 0)
    # Dark tail curls behind the body.
    tip = round(4*wave)
    points = [(x+7,54),(x+15,54),(x+21,52),(x+25,48),(x+26,43),
              (x+25+tip//2,39),(x+21+tip,36+tip//2)]
    if nap:
        points = [(x+3,55),(x+14,55),(x+22,54),(x+25,50),(x+25,46),(x+22,42),(x+18,41)]
    for radius in (5, 3):
        for i, ((a,b),(c,d)) in enumerate(zip(points,points[1:])):
            for j in range(6):
                px,py = round(a+(c-a)*j/5),round(b+(d-b)*j/5)
                p.oval(px,py,radius,radius,'k' if radius==5 else 'BCDDDC'[i])
    body = 50 if nap else 45-rise
    p.oval(x+2,body,17,10 if nap else 15,'k')
    p.oval(x+2,body,15,8 if nap else 13,'S')
    p.oval(x+1,body-1,14,7 if nap else 12,'s')
    p.oval(x-3,body+2,11,6 if nap else 11,'s')
    p.oval(x-3,body+1,9,7 if nap else 9,'w')
    for i in (-1,1):
        px,py=x+i*7,56-bounce
        if (play or mode=='wave') and i==1:
            px,py=x+15,46-round(3*wave)-bounce
        p.oval(px,py,6,5,'k')
        p.oval(px,py,4,3,'D')
        p.oval(px,py-1,4,2,'C')
        if py<48:
            p.oval(px,py,2,1,'p')
            for a in (-2,0,2):
                p.box(px+a,py-2,px+a,py-2,'r')
        else:
            p.box(px-2,py+1,px-2,py+2,'B')
            p.box(px+1,py+1,px+1,py+2,'B')
    if nap:
        x-=6
    face(p,x,y,phase,closed=nap or cheer or mode=='blink' or eating and wave>0,
         happy=cheer,mouth=(mode=='talk' and phase%4<2) or cheer)
    if not nap:
        p.stamp(x-8,y+12,BOW)
    if cheer:
        p.stamp(x-20,4-round(wave*2),HEART)
        p.stamp(x+13,1+round(wave*1.5),['nr.nr','nnnnn','.nnn.','..n..'])
    if mode=='snuggle':
        p.grid=[[' ']*W for _ in range(2)]+p.grid[:-2]
    if mode=='sleep':
        for i in range(2):
            p.stamp(31+i*10,13-i*8+round(wave*2),['vvvvv','...v.','..v..','.v...','vvvvv'])
    if eating:
        p.oval(x,53,11,4,'e')
        for i in range(6):p.oval(x-8+i*3,52+i%2,2,1,'b' if i%2 else 'j')
        p.stamp(x-12,54,['k'*25,'k'+'a'*23+'k','.k'+'v'*21+'k.','..k'+'v'*19+'k..','...k'+'u'*17+'k...','....'+'k'*17+'....'])
        p.stamp(x-2,55,['pprpp','ppppp','.ppp.','..p..'])
    if play:
        a=round(12+7*wave); b=52-round(abs(wave)*6)
        p.oval(a,b,7,7,'k');p.oval(a,b,5,5,'n')
        p.line(a-4,b-1,a+2,b+4,'f');p.line(a-4,b-3,a+4,b+2,'q')
        p.line(a,b-4,a+4,b-1,'p')
    return p.png(scale,transparent)

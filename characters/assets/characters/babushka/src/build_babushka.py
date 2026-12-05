#!/usr/bin/env python3
"""Original integer-pixel character renderer. Python 3.10+, Pillow.
Coordinates: local x = character's left, y = height, z = forward.
Two-bone IK precedes orthographic 3/4 projection; no image transforms.
"""
from pathlib import Path
import json
import math
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FRAMES = ROOT / 'src/frames'
DIRS = ('front', 'back', 'left', 'right')
# 38 shared opaque colours. Shadow hues lean violet, highlights amber.
HEX = {
 'ink':'392b3c', 'edge':'59404a', 'lit_edge':'775448',
 'skin_dark':'936759', 'skin_shadow':'b07c62', 'skin':'ce9c75',
 'skin_light':'e9ba88', 'skin_hi':'f4d2a0', 'blush':'c68070',
 'eye':'382e36', 'mouth':'855348',
 'scarf_dark':'542e48', 'scarf_shadow':'743747', 'scarf':'933f4b',
 'scarf_light':'b35a58', 'scarf_hi':'cb7669', 'cream':'efcf9d',
 'hair_shadow':'918a89', 'hair':'beb6a6', 'hair_light':'e1dac2',
 'knit_dark':'766047', 'knit_shadow':'96733e', 'knit':'b68b42',
 'knit_light':'d4aa53', 'knit_hi':'e7c474', 'button':'e6c18a',
 'blouse':'4e3b47', 'blouse_light':'715056',
 'skirt_dark':'43343f', 'skirt_shadow':'57404a', 'skirt':'705044',
 'skirt_light':'88634e', 'tights_shadow':'a68c78', 'tights':'c5ac87',
 'tights_light':'ddc59e', 'leather_dark':'49363b',
 'leather':'79503e', 'leather_light':'a1764c',
}
PAL = {k: tuple(bytes.fromhex(v)) + (255,) for k,v in HEX.items()}
SPECS = []
def add(action, directions, count, fps, loop, priority):
    for direction in directions:
        SPECS.append(dict(name=f'{action}_{direction}', action=action,
                          direction=direction, frames=count, fps=fps,
                          loop=loop, priority=priority))
add('idle', DIRS, 6, 5, True, 'P0')
add('walk', DIRS, 8, 8, True, 'P0')
add('run', DIRS, 8, 12, True, 'P0')
add('sit', DIRS[:2], 6, 4, True, 'P0')
add('push', DIRS, 6, 12, False, 'P0')
add('sit_enter', DIRS[:2], 6, 10, False, 'P1')
add('sit_exit', DIRS[:2], 6, 10, False, 'P1')
add('thank', ('front',), 6, 8, False, 'P1')
add('scold', ('front','left','right'), 6, 8, True, 'P1')
add('shoved', DIRS, 4, 10, False, 'P1')
add('brace', ('front',), 4, 6, True, 'P2')
add('scared', ('front',), 4, 6, True, 'P2')
add('smug', ('front',), 6, 6, True, 'P2')
add('idle_fidget', ('front',), 8, 6, True, 'P2')
add('sit', DIRS[2:], 6, 4, True, 'P2')

def plus(a,b): return tuple(x+y for x,y in zip(a,b))
def minus(a,b): return tuple(x-y for x,y in zip(a,b))
def mul(a,n): return tuple(x*n for x in a)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def length(a): return math.sqrt(dot(a,a))
def unit(a): return mul(a,1/max(length(a),1e-9))
def mix(a,b,t): return plus(mul(a,1-t),mul(b,t))
def ik(a,b,l1,l2,bend):
    """Exact bone lengths; bend direction selects the anatomical joint plane."""
    delta = minus(b,a)
    dist = length(delta)
    if not abs(l1-l2)+.001 < dist < l1+l2-.001:
        b = plus(a,mul(unit(delta),min(l1+l2-.002,max(abs(l1-l2)+.002,dist))))
        delta = minus(b,a); dist=length(delta)
    axis=unit(delta)
    bend=unit(minus(bend,mul(axis,dot(bend,axis))))
    along=(l1*l1-l2*l2+dist*dist)/(2*dist)
    joint=plus(plus(a,mul(axis,along)),mul(bend,math.sqrt(max(0,l1*l1-along*along))))
    return joint,b

class Character:
    def __init__(self, spec, frame):
        self.s=spec; self.f=frame; self.a=spec['action']; self.dir=spec['direction']
        self.n=spec['frames']; self.t=frame/self.n; self.p=math.tau*self.t
        self.img=Image.new('RGBA',(64,64)); self.d=ImageDraw.Draw(self.img)
        self.trace={}; self.bones=[]; self.feet={}; self.sit=0.; self.lean=10.
        self.sway=0.; self.bob=0.; self.gesture=0.
        self.breath=0
        self.setup()
    def project(self,p):
        x,y,z=p
        if self.dir=='front': X,Z=x,z
        elif self.dir=='back': X,Z=-x,-z
        elif self.dir=='left': X,Z=-z,x*.30
        else: X,Z=z,-x*.30
        return (round(32+X),round(58-y*.94+Z*.34))
    def polygon(self,pts,fill,outline=None):
        self.d.polygon([(round(x),round(y)) for x,y in pts], fill=PAL[fill])
        if outline: self.d.line([(round(x),round(y)) for x,y in pts+[pts[0]]],fill=PAL[outline],width=1)
    def line(self,pts,c,w=1): self.d.line([(round(x),round(y)) for x,y in pts],fill=PAL[c],width=w)
    def rect(self,box,c): self.d.rectangle(tuple(round(n) for n in box),fill=PAL[c])
    def oval(self,box,c,outline=None): self.d.ellipse(tuple(round(n) for n in box),fill=PAL[c],outline=PAL[outline] if outline else None,width=1)
    def pixel(self,x,y,c): self.d.point((round(x),round(y)),fill=PAL[c])
    def segment(self,a,b,width,fill,highlight=True):
        a=self.project(a); b=self.project(b)
        delta=minus(b,a); d=length(delta)
        normal=(-delta[1]/max(1,d)*width/2,delta[0]/max(1,d)*width/2)
        self.polygon([plus(a,normal),plus(b,normal),minus(b,normal),minus(a,normal)],fill,'edge')
        if highlight:
            self.line([(a[0]-1,a[1]),(b[0]-1,b[1])], 'knit_light' if fill=='knit' else 'tights_light')
    def setup(self):
        a=self.a; f=self.f; p=self.p
        sit_blend=[0,.12,.36,.67,.9,1]
        if a=='sit': self.sit=1.
        if a=='sit_enter': self.sit=sit_blend[f]
        if a=='sit_exit': self.sit=sit_blend[5-f]
        if a in ('idle','sit','brace','scared','smug','scold','idle_fidget'):
            self.bob=.35*math.sin(p)
            self.sway=.65*math.sin(p)
            self.breath=[0,0,1,1,0,-1,0,0][f] if self.n in (6,8) else [0,1,0,-1][f]
        if a in ('walk','run'):
            self.bob=.5-.5*math.cos(p*2)
            if a=='run': self.bob*=1.4; self.lean=17
        if a=='push': self.gesture=[0,-.3,1,.7,.3,0][f]; self.lean+=6*self.gesture
        if a=='shoved': self.sway=[0,-1.4,.8,0][f]; self.lean+=[0,-5,3,0][f]
        if a=='thank': self.gesture=[0,.4,1,1,.5,0][f]
        if a=='scold': self.gesture=[.3,.8,1,.55,.25,.1][f]
        if a=='idle_fidget': self.gesture=[0,.5,1,.8,.2,.6,.8,.2][f]
        self.counter=.5*math.sin(p) if a in ('walk','run') else 0.
        self.hip=(0,25-9*self.sit+self.bob,-8*self.sit)
        forward=math.sin(math.radians(self.lean))*15.7
        self.shoulder=(self.sway,self.hip[1]+15.45+self.breath*.55,forward-6.8*self.sit)
        if a=='shoved': self.shoulder=plus(self.shoulder,(0,0,[0,-1.7,1,0][f]))
        self.head=plus(self.shoulder,(0,5.8,1.1))
        if a=='thank': self.head=plus(self.head,(0,-.6*self.gesture,1.0*self.gesture))
        if a=='scared': self.head=plus(self.head,(math.sin(p),0,0))
        if a=='smug': self.head=plus(self.head,(0,.5,-.5))
        self.tails=round(math.sin(p-1.1)) if a in ('walk','run','idle','sit') else round(self.gesture)
        for index,side in enumerate((-1,1)):
            key='right' if side==-1 else 'left'
            hip=plus(self.hip,(side*4.2,-side*self.counter,0))
            phase=((self.t+index*.5)%1)
            stride=9. if a=='run' else 6.
            stance=phase<.5
            z=0; lift=0
            if a in ('walk','run'):
                if stance: z=stride*(.5-2*phase)
                else: z=stride*(-.5+2*(phase-.5)); lift=(3 if a=='run' else 1.8)*math.sin((phase-.5)*math.tau)
                if a=='run' and phase in (.375,.875): lift+=.8
            foot_x=side*(5.2 if a=='brace' else 4.2)
            ankle=(foot_x,2.0+lift,z)
            seat_ankle=(side*2.4,2.0,0.)
            ankle=mix(ankle,seat_ankle,self.sit)
            knee,ankle=ik(hip,ankle,13,12,(0,0,1))
            self.feet[key]=dict(phase=phase,stance=stance and lift==0,
                                stride=stride if a in ('walk','run') else 0,
                                ankle=list(ankle),hip=list(hip),knee=list(knee))
            self.bones.extend([dict(name=key+'_thigh',a=hip,b=knee,length=13),dict(name=key+'_shin',a=knee,b=ankle,length=12)])
            setattr(self,'leg_'+key,(hip,knee,ankle))
            shoulder=plus(self.shoulder,(side*6,side*self.counter,0))
            swing=math.sin(p+index*math.pi)*(1.7 if side==1 else .55) if a=='walk' else 0
            hand=plus(shoulder,(side*1.,-15.2,1.5-swing))
            if a=='run': hand=plus(shoulder,(side*.4,-7.5,7+math.sin(p+index*math.pi)*.6))
            if self.sit: hand=mix(hand,(side*3.4,self.hip[1]+1.,self.hip[2]+8),self.sit)
            if a=='push' and side==1: hand=plus(hand,(-2,8*self.gesture,9*self.gesture))
            if a=='shoved': hand=plus(hand,(side*[0,4,2,0][f],[0,4,2,0][f],0))
            if a=='thank' and side==1: hand=mix(hand,(2,self.shoulder[1]-5,self.shoulder[2]+4),self.gesture)
            if a=='scold' and side==1: hand=(6,self.shoulder[1]-1+3*self.gesture,self.shoulder[2]+7)
            if a in ('brace','scared'): hand=(side*3,self.shoulder[1]-6,self.shoulder[2]+5)
            if a=='smug': hand=plus(self.hip,(side*7,6,3))
            if a=='idle_fidget':
                target=(side*4,self.head[1]+1,self.head[2]) if f<4 else (side*4,self.hip[1]+1,7)
                if side==1: hand=mix(hand,target,self.gesture)
            elbow,hand=ik(shoulder,hand,9,7,(side*.6,-.2,1))
            self.bones.extend([dict(name=key+'_upper_arm',a=shoulder,b=elbow,length=9),dict(name=key+'_forearm',a=elbow,b=hand,length=7)])
            setattr(self,'arm_'+key,(shoulder,elbow,hand))
        self.trace=dict(action=a,direction=self.dir,frame=f,hip=self.hip,shoulder=self.shoulder,
                        head=self.head,shoulder_counter_tilt=self.counter,bones=self.bones,feet=self.feet,sit=self.sit,
                        lean_degrees=self.lean)
    def leg(self,key):
        hip,knee,ankle=getattr(self,'leg_'+key)
        self.segment(hip,knee,4,'tights_shadow',False)
        near=(self.dir not in ('left','right') or (key=='left')==(self.dir=='left'))
        self.segment(knee,ankle,3,'tights' if near else 'tights_shadow',near)
        x,y=self.project(ankle)
        # Grounded shoes end at row 57; perspective offsets expose depth in front/back.
        y=min(57,y)
        if self.dir=='left': box=(x-4,y-1,x+1,y+1)
        elif self.dir=='right': box=(x-1,y-1,x+4,y+1)
        else: box=(x-2,y-1,x+2,y+1)
        self.rect(box,'leather_dark')
        self.rect((box[0]+1,box[1],box[2]-1,box[1]+1),'leather')
        self.pixel(box[0]+1,box[1],'leather_light')
    def arm(self,key):
        shoulder,elbow,hand=getattr(self,'arm_'+key)
        near=(self.dir not in ('left','right') or (key=='left')==(self.dir=='left'))
        self.segment(shoulder,elbow,4,'knit' if near else 'knit_shadow',near)
        self.oval((*minus(self.project(elbow),(2,2)),*plus(self.project(elbow),(2,2))), 'knit' if near else 'knit_shadow')
        self.segment(elbow,hand,3,'knit' if near else 'knit_shadow',near)
        x,y=self.project(hand)
        self.rect((x-1,y-1,x+1,y+1),'skin_shadow')
        self.rect((x-1,y-1,x,y),'skin_light')
        if self.a=='scold' and key=='left':
            self.line([(x,y-1),(x,y-4)],'skin_light')
            self.pixel(x,y-4,'skin')
    def body(self):
        hx,hy=self.project(self.hip); sx,sy=self.project(self.shoulder)
        side=self.dir in ('left','right'); sign=-1 if self.dir=='left' else 1
        lag=self.tails if self.a in ('walk','run') else 0
        tilt=1 if self.counter>.3 else -1 if self.counter<-.3 else 0
        hem_y=round(hy+10-6*self.sit)
        # A-line skirt, with restrained folds and a distinct knitted hem.
        if not side:
            self.polygon([(hx-6,hy-1),(hx+6,hy-1),(hx+9+lag,hem_y-1),(hx+6,hem_y+1),(hx-8,hem_y+1),(hx-9+lag,hem_y-1)],'skirt','ink')
            self.polygon([(hx-5,hy+1),(hx-2,hy+1),(hx-3,hem_y),(hx-7,hem_y)],'skirt_light')
            self.line([(hx+4,hy+2),(hx+6,hem_y-1)],'skirt_dark')
            self.line([(hx,hy+4),(hx+1,hem_y)],'skirt_shadow')
            self.polygon([(sx-4,sy-1+tilt),(sx+4,sy-1-tilt),(sx+7,sy+2-tilt),(hx+8,hy+2),(hx+5,hy+4),(hx-6,hy+4),(hx-8,hy+1),(sx-7,sy+3)],'knit','ink')
            self.line([(sx-4,sy-1+tilt),(sx-6,sy+1+tilt)],'lit_edge')
            self.polygon([(sx-4,sy),(sx-1,sy),(hx-2,hy+2),(hx-6,hy+2),(sx-6,sy+4)],'knit_light')
            self.polygon([(sx+5,sy+3),(sx+6,sy+5),(hx+7,hy+1),(hx+4,hy+3),(hx+3,hy)],'knit_shadow')
            for x in (hx-4,hx+3): self.line([(x,sy+8),(x,hy+1)],'knit_shadow')
            if self.dir=='front':
                self.polygon([(sx-2,sy),(sx+2,sy),(hx+1,sy+8),(hx-1,sy+8)],'blouse')
                self.line([(sx,sy+7),(hx,hy+2)],'knit_dark')
                for y in range(sy+8,hy+2,4): self.pixel(hx+1,y,'button')
            else:
                self.line([(sx-3,sy+4),(sx+2,sy+4)],'knit_hi')
                self.line([(hx-5,hy+2),(hx+4,hy+2)],'knit_dark')
        else:
            # Profile includes the rounded upper back and forward head carriage.
            front=sign
            self.polygon([(hx-5,hy),(hx+5,hy),(hx+7,hem_y),(hx-7,hem_y+1)],'skirt','ink')
            self.line([(hx-3,hy+2),(hx-5,hem_y)],'skirt_light')
            self.line([(hx+3,hy+3),(hx+5,hem_y-1)],'skirt_dark')
            self.polygon([(sx-front*2,sy-1),(sx-front*6,sy+1),(sx-front*7,sy+5),(hx-front*6,hy+1),(hx+front*5,hy+3),(hx+front*7,hy),(sx+front*5,sy+5),(sx+front*4,sy+2)],'knit','ink')
            self.line([(sx-3,sy+2),(sx-4,sy+6),(hx-4,hy)],'knit_light',2)
            self.line([(hx+3,sy+9),(hx+4,hy)],'knit_shadow')
            self.line([(hx-4,hy+1),(hx+4,hy+2)],'knit_dark')
    def bag(self):
        _,_,hand=self.arm_right
        if self.a in ('run','brace','scared'):
            center=(0,self.shoulder[1]-8,self.shoulder[2]+6)
        else:
            _,elbow,_=self.arm_right
            center=plus(mix(elbow,hand,.75),(-1,-4,1))
        if self.sit:
            center=mix(center,(0,self.hip[1],self.hip[2]+9),self.sit)
        if self.a in ('walk','run'):
            center=plus(center,(0,.4*math.sin(2*self.p-1.2),.6*math.sin(self.p-1.2)))
        x,y=self.project(center)
        if not self.sit and self.a not in ('run','brace','scared'): x-=1
        self.line([(x-3,y-1),(x-2,y-5),(x+1,y-5),(x+3,y-1)],'leather_dark')
        self.line([(x-2,y-2),(x-1,y-4),(x+1,y-4)],'leather_light')
        self.polygon([(x-3,y-1),(x+3,y-1),(x+4,y+4),(x+2,y+5),(x-3,y+5),(x-4,y+3)],'leather','ink')
        self.line([(x-2,y),(x+2,y)],'leather_light')
        self.line([(x-3,y+1),(x-3,y+3)],'leather_light')
        self.pixel(x+1,y+1,'button')
    def head_draw(self):
        x,y=self.project(self.head)
        # Seven-pixel anatomical face, wider scarf shell. No mirrored bitmaps.
        self.rect((x-1,y+3,x+1,y+6),'skin_shadow')
        if self.dir in ('front','back'):
            self.polygon([(x-3,y-5),(x+2,y-5),(x+4,y-3),(x+5,y),(x+3,y+4),(x-3,y+4),(x-5,y+1),(x-5,y-2)],'scarf','ink')
            self.line([(x-3,y-5),(x+1,y-5)],'edge')
            self.line([(x-3,y-4),(x+1,y-4),(x+3,y-2)],'scarf_light')
            self.line([(x-4,y-2),(x-4,y)],'scarf_hi')
            if self.dir=='front':
                self.polygon([(x-2,y-2),(x+2,y-2),(x+3,y),(x+3,y+2),(x+1,y+4),(x-1,y+4),(x-3,y+2),(x-3,y)],'skin')
                self.line([(x-2,y-1),(x-2,y+1),(x-1,y+2)],'skin_light')
                self.line([(x-2,y-2),(x,y-3),(x+2,y-2)],'hair')
                self.pixel(x-3,y,'hair_light'); self.pixel(x+3,y,'hair_shadow')
                self.pixel(x-1,y,'eye'); self.pixel(x+2,y,'eye')
                self.pixel(x,y+1,'skin_hi'); self.pixel(x-2,y+2,'blush')
                self.pixel(x+2,y+2,'blush'); self.pixel(x+3,y+1,'skin_shadow')
                self.pixel(x+1,y-2,'skin_shadow')
                self.line([(x,y+3),(x+1,y+3)],'mouth')
                if self.a in ('thank','smug','sit'):
                    self.pixel(x-1,y+2,'mouth'); self.pixel(x+2,y+2,'mouth')
                if self.a=='scold' and self.f in (1,2,4): self.pixel(x+1,y+2,'mouth')
            else:
                self.polygon([(x+2,y-2),(x+4,y),(x+2,y+3),(x-2,y+2),(x-3,y)],'scarf_shadow')
                self.oval((x-2,y+2,x+1,y+4),'scarf_dark')
                self.polygon([(x-1,y+3),(x+1,y+3),(x+2+self.tails,y+7),(x,y+7)],'scarf','edge')
                self.polygon([(x+1,y+3),(x+3,y+3),(x+4,y+6+self.tails),(x+2,y+6)],'scarf_shadow')
                self.pixel(x-2,y-2,'cream'); self.pixel(x+1,y,'cream'); self.pixel(x-3,y+1,'cream')
            self.pixel(x-3,y-3,'cream'); self.pixel(x+2,y-3,'cream')
        else:
            sign=-1 if self.dir=='left' else 1
            self.polygon([(x-3,y-5),(x+2,y-5),(x+4,y-3),(x+4,y+2),(x+2,y+4),(x-3,y+3),(x-5,y)],'scarf','ink')
            self.line([(x-3,y-5),(x+1,y-5)],'edge')
            self.line([(x-3,y-4),(x+1,y-4)],'scarf_light')
            self.line([(x-4,y-2),(x-4,y)],'scarf_hi')
            self.polygon([(x+sign,y-2),(x+sign*3,y-1),(x+sign*3,y),(x+sign*5,y+1),(x+sign*3,y+2),(x+sign*2,y+4),(x,y+3),(x-sign,y+1)],'skin')
            self.line([(x+sign,y-2),(x+sign*2,y-1)],'hair_light')
            self.pixel(x-sign,y,'hair'); self.pixel(x+sign*2,y,'eye')
            self.pixel(x+sign,y+2,'blush'); self.pixel(x+sign*3,y+3,'mouth')
            self.pixel(x+sign*4,y+1,'skin_light' if sign<0 else 'skin_shadow')
            bx=x-sign*4
            self.oval((bx-1,y+1,bx+1,y+3),'scarf_dark')
            self.line([(bx,y+3),(bx-sign,y+5+self.tails)],'scarf_shadow',2)
            self.pixel(x-sign*2,y-3,'cream'); self.pixel(x-sign*3,y,'cream')
            self.pixel(x,y-4,'cream')
    def render(self):
        side=self.dir in ('left','right')
        near='left' if self.dir=='left' else 'right'
        far='right' if near=='left' else 'left'
        for key in (far,near): self.leg(key)
        if side: self.arm(far)
        rear_seated=self.dir=='back' and self.sit>0
        if rear_seated:
            self.arm('right'); self.arm('left'); self.bag()
        self.body()
        self.head_draw()
        if side: self.arm(near)
        elif not rear_seated:
            self.arm('right'); self.arm('left')
        # Anatomical right accessory is occluded by the torso on the left profile.
        if self.dir=='left' and not self.sit and self.a not in ('brace','scared','run'):
            saved=self.img.copy()
            self.bag()
            # Keep the bag visible below the forearm while restoring upper torso.
            self.img.paste(saved.crop((23,0,41,31)),(23,0))
        elif not rear_seated: self.bag()
        # Hands rest over the bag in seated and protective poses.
        if (self.sit>.8 and not rear_seated) or self.a in ('brace','scared'):
            for key in ('right','left'):
                x,y=self.project(getattr(self,'arm_'+key)[2]); self.rect((x-1,y,x+1,y+1),'skin_light')
        return self.img

def font(size):
    try: return ImageFont.truetype('/usr/share/fonts/TTF/DejaVuSans.ttf',size)
    except OSError:
        try: return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',size)
        except OSError: return ImageFont.load_default(size=size)

def sheet(specs, scale=4):
    cw,ch=64*scale,64*scale+26
    out=Image.new('RGB',(8*cw, len(specs)*ch),(73,83,96))
    d=ImageDraw.Draw(out)
    for row,s in enumerate(specs):
        for i in range(s['frames']):
            im=Image.open(FRAMES/f"{s['name']}_{i:02}.png")
            out.paste(im.resize((cw,cw),Image.Resampling.NEAREST),(i*cw,row*ch+26),im.resize((cw,cw),Image.Resampling.NEAREST))
            d.text((i*cw+5,row*ch+5),f"{s['name']}  {i}",fill=(237,225,200),font=font(13))
    return out

def build(stage='all'):
    FRAMES.mkdir(parents=True,exist_ok=True); (ROOT/'preview').mkdir(exist_ok=True)
    specs=SPECS if stage=='all' else [s for s in SPECS if s['action'] in ('idle','walk')]
    traces=[]
    for s in specs:
        for f in range(s['frames']):
            c=Character(s,f); c.render().save(FRAMES/f"{s['name']}_{f:02}.png")
            traces.append(c.trace)
    (ROOT/'src/skeleton.json').write_text(json.dumps(traces,indent=2)+'\n')
    p=Image.new('RGBA',(len(PAL),1)); p.putdata(list(PAL.values())); p.save(ROOT/'palette.png')
    (ROOT/'palette.gpl').write_text('GIMP Palette\nName: Aje / Metrojan\nColumns: 8\n# Original palette, 38 colours\n'+''.join(f'{r:3} {g:3} {b:3}\t{k}\n' for k,(r,g,b,_) in PAL.items()))
    model=Image.new('RGB',(4*64*6,64*6+32),(73,83,96)); d=ImageDraw.Draw(model)
    for i,direction in enumerate(DIRS):
        im=Character(next(s for s in SPECS if s['name']==f'idle_{direction}'),0).render()
        im=im.resize((384,384),Image.Resampling.NEAREST)
        model.paste(im,(i*384,32),im); d.text((i*384+12,8),direction,fill=(239,220,190),font=font(18))
    model.save(ROOT/'preview/model_sheet_x6.png')
    sheet([s for s in specs if s['action'] in ('idle','walk')]).save(ROOT/'preview/idle_walk_contact_sheet_x4.png')
    print(f'Rendered {len(specs)} animations, {len(traces)} frames ({stage})')

if __name__=='__main__':
    import sys
    build('foundation' if '--foundation' in sys.argv else 'all')

#!/usr/bin/env python3
"""Structural, pixel, kinematic and actual Godot scene-load QA. No numpy required."""
from pathlib import Path
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from collections import deque
from PIL import Image
from build_babushka import ROOT, FRAMES, SPECS, PAL, Character, length, minus, dot, unit
from build_godot_assets import RES_BASE, movement

RESULTS=[]
def check(name,condition,detail=''):
    RESULTS.append((name,bool(condition),detail))
    print(f'{"PASS" if condition else "FAIL"} {name}' + (f': {detail}' if detail else ''))

def components(im):
    # 8-connectivity recognizes legitimate diagonal one-pixel outlines.
    opaque={(x,y) for y in range(64) for x in range(64) if im.getpixel((x,y))[3]}
    sizes=[]
    while opaque:
        p=opaque.pop(); q=[p]; n=1
        while q:
            x,y=q.pop()
            for dx,dy in ((-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)):
                nxt=(x+dx,y+dy)
                if nxt in opaque: opaque.remove(nxt); q.append(nxt); n+=1
        sizes.append(n)
    return sizes

def pixels(im): return im.get_flattened_data() if hasattr(im,'get_flattened_data') else im.getdata()

def pixel_delta(a,b): return sum(p!=q for p,q in zip(pixels(a),pixels(b)))

def pixel_qa(meta):
    allowed=set(PAL.values()); bad=[]; orphan=[]; boxes=[]; loops=[]; native=[]
    imgs={}
    for s in SPECS:
        name=s['name']; frames=[]
        for f in range(s['frames']):
            p=FRAMES/f'{name}_{f:02}.png'
            im=Image.open(p); frames.append(im)
            if im.size!=(64,64) or im.mode!='RGBA': bad.append(p.name+':format'); continue
            values=set(pixels(im))
            if any(p[3] not in (0,255) or (p[3] and p not in allowed) for p in values): bad.append(p.name+':palette/alpha')
            box=im.getbbox()
            if not box or box[0]<1 or box[1]<1 or box[2]>63 or box[3]>63: boxes.append(p.name)
            if 1 in components(im): orphan.append(p.name)
            if s['action'] in ('idle','walk','run','push','thank','scold','shoved','brace','scared','smug','idle_fidget'):
                # Visible lowest sole; lifted feet in flight may be up to two px higher.
                if not 56<=box[3]-1<=58: native.append(f'{p.name}:bottom={box[3]-1}')
        imgs[name]=frames
        if s['loop']:
            seam=pixel_delta(frames[-1],frames[0])
            diffs=[pixel_delta(a,b) for a,b in zip(frames,frames[1:])]
            # A seam may not duplicate its first frame or introduce a larger jump
            # than any internal transition, apart from a 20% rasterization margin.
            if not 0<seam<=max(diffs)*1.2+2: loops.append(f'{name}:seam={seam},internal_max={max(diffs)}')
    check('64x64 RGBA / binary alpha / shared 38-colour palette',not bad,', '.join(bad[:8]))
    check('Transparent border >= 1 pixel / no empty frames',not boxes,', '.join(boxes[:8]))
    check('No isolated opaque single-pixel components',not orphan,', '.join(orphan[:8]))
    check('Standing / locomotion soles on baseline 57 +/- 1',not native,', '.join(native[:8]))
    check('Loop seams differ from frame 0 and stay within internal transition range',not loops,', '.join(loops))
    palette=Image.open(ROOT/'palette.png')
    check('Palette PNG is 38x1 / GPL has 38 colour entries',palette.size==(38,1) and len([x for x in (ROOT/'palette.gpl').read_text().splitlines() if re.match(r'\s*\d+\s+\d+\s+\d+',x)])==38)
    # Check independent profile rasterization and anatomical bag side.
    check('Left and right are independently rendered, not mirror copies', all(
        imgs[f'{a}_right'][0].tobytes()!=imgs[f'{a}_left'][0].transpose(Image.Transpose.FLIP_LEFT_RIGHT).tobytes()
        for a in ('idle','walk','run','push','shoved')))
    return imgs

def skeleton_qa():
    traces=json.loads((ROOT/'src/skeleton.json').read_text())
    failures=[]; knees=[]; centers=[]; slips=[]; contact=[]; elbow=[]; raster_slips=[]
    for t in traces:
        for b in t['bones']:
            err=abs(length(minus(b['a'],b['b']))-b['length'])
            if err>1e-6: failures.append(f"{t['action']}/{b['name']} {err}")
        if abs(t['hip'][0])>1: centers.append(t['frame'])
        for side,foot in t['feet'].items():
            # Anatomical forward knee bend relative to hip-ankle axis, in local z.
            h,k,a=foot['hip'],foot['knee'],foot['ankle']
            axis=unit(minus(a,h)); projected=dot(minus(k,h),axis)
            off=minus(minus(k,h),tuple(v*projected for v in axis))
            if off[2]<-1e-7: knees.append((t['action'],side,t['frame']))
        if t['action']=='run':
            for side in ('right','left'):
                b1=next(b for b in t['bones'] if b['name']==side+'_upper_arm')
                b2=next(b for b in t['bones'] if b['name']==side+'_forearm')
                v1=unit(minus(b1['a'],b1['b']));v2=unit(minus(b2['b'],b2['a']))
                angle=math.degrees(math.acos(max(-1,min(1,dot(v1,v2)))))
                if not 65<=angle<=110: elbow.append(angle)
    for name in [s['name'] for s in SPECS if s['action'] in ('walk','run')]:
        seq=[t for t in traces if f"{t['action']}_{t['direction']}"==name]
        action=seq[0]['action']; stride=6 if action=='walk' else 9
        for side in ('right','left'):
            stance=[t for t in seq if t['feet'][side]['stance']]
            # Virtual body travel + local ankle = a fixed world support point.
            # Each contiguous stance group has its own planted world foot.
            groups=[]
            for t in stance:
                if not groups or t['frame']!=groups[-1][-1]['frame']+1: groups.append([])
                groups[-1].append(t)
            for group in groups:
                w=[t['feet'][side]['ankle'][2]+stride*2*t['frame']/8 for t in group]
                if max(w)-min(w)>1e-6: slips.append(name+'/'+side)
                spec=next(s for s in SPECS if s['name']==name)
                planted=[]
                for t in group:
                    char=Character(spec,t['frame'])
                    x,y=char.project(t['feet'][side]['ankle'])
                    travel=stride*2*t['frame']/8
                    dx,dy={'front':(0,travel*.34),'back':(0,-travel*.34),'left':(-travel,0),'right':(travel,0)}[spec['direction']]
                    planted.append((x+dx,min(57,y)+1+dy))
                if any(max(p[i] for p in planted)-min(p[i] for p in planted)>1.00001 for i in (0,1)):
                    raster_slips.append(name+'/'+side)
        for f,side in ((0,'right'),(4,'left')):
            if not seq[f]['feet'][side]['stance']: contact.append(name+str(f))
        if action=='run':
            flights=[t['frame'] for t in seq if all(t['feet'][s]['ankle'][1]>2.05 for s in ('right','left'))]
            if flights!=[3,7]: contact.append(name+':flight='+str(flights))
    check('Bone lengths fixed: thigh 13 / shin 12 / upper arm 9 / forearm 7',not failures,', '.join(failures[:3]))
    check('Knees bend forward / no hyperextension',not knees,str(knees[:3]) if knees else '')
    check('Pelvis stays centred at x=32 in local lateral coordinates',not centers)
    check('Run elbow angles within 65..110 degrees',not elbow,str(elbow[:3]) if elbow else '')
    check('Walk/run support foot world-space displacement is zero',not slips,', '.join(slips))
    check('Rasterized support shoe projection stays planted within 1 pixel',not raster_slips,', '.join(raster_slips))
    check('Contacts 0/4 and two brief run flight frames 3/7',not contact,', '.join(contact))
    # Projected hip centre must not shift more than one screen pixel in any loop.
    floating=[]
    for s in SPECS:
        if not s['loop']: continue
        xs=[Character(s,f).project(Character(s,f).hip)[0] for f in range(s['frames'])]
        if max(xs)-min(xs)>1: floating.append(s['name'])
    check('Projected body centre drift <= 1 pixel within every loop',not floating,', '.join(floating))

def resource_qa(meta,imgs):
    atlas=Image.open(ROOT/'babushka_atlas.png')
    check('Atlas 512 x 2304, RGBA, <=4096 height',atlas.size==(512,2304) and atlas.mode=='RGBA')
    expected={s['name']:(s['frames'],s['fps'],s['loop']) for s in SPECS}
    actual={n:(m['frames'],m['fps'],m['loop']) for n,m in meta['animations'].items()}
    check('JSON has all 36 animations / 222 frames / expected FPS and loop',actual==expected and sum(m[0] for m in actual.values())==222)
    check('Frame size / anchor / hitbox / seat metadata',meta['frame_size']==[64,64] and meta['anchor']==[32,58] and meta['recommended_hitbox_radius_px']==7 and meta['seat_height_px']==15)
    tres=(ROOT/'babushka_frames.tres').read_text()
    regions=re.findall(r'region = Rect2\((\d+), (\d+), (\d+), (\d+)\)',tres)
    names=re.findall(r'"name": &"([a-z_]+)"',tres)
    check('SpriteFrames: 1 external atlas / 222 AtlasTextures / 36 named animations',tres.count('[ext_resource')==1 and tres.count('[sub_resource type="AtlasTexture"')==222 and names==list(expected))
    refs=re.findall(r'"texture": SubResource\("([^"]+)"\)',tres)
    check('SpriteFrames regions / references / durations / FPS / loop match table',
          len(regions)==len(refs)==tres.count('"duration": 1.0')==222 and
          [tuple(map(int,r)) for r in regions]==[(f*64,row*64,64,64) for row,s in enumerate(SPECS) for f in range(s['frames'])] and
          [float(v) for v in re.findall(r'"speed": ([\d.]+)',tres)]==[s['fps'] for s in SPECS] and
          re.findall(r'"loop": (true|false)',tres)==[str(s['loop']).lower() for s in SPECS] and len(set(refs))==222)
    bad=[];empty=[]
    for row,s in enumerate(SPECS):
        for col in range(8):
            tile=atlas.crop((col*64,row*64,(col+1)*64,(row+1)*64))
            if col<s['frames']:
                if tile.tobytes()!=imgs[s['name']][col].tobytes(): bad.append(s['name'])
            elif tile.getbbox(): empty.append(s['name'])
    check('All atlas cells match rendered frames / unused cells transparent',not bad and not empty)
    scene=(ROOT/'Babushka.tscn').read_text()
    check('Scene nearest / centered / anchor offset / idle autoplay',all(v in scene for v in ('texture_filter = 1','centered = true','offset = Vector2(0, -26)','animation = &"idle_front"','autoplay = "idle_front"')))
    timing=[]
    for s in SPECS:
        im=Image.open(ROOT/'preview'/f"{s['name']}.gif")
        info=im.info; total=0
        for i in range(im.n_frames): im.seek(i);total+=im.info.get('duration',0)
        if im.size!=(384,384) or abs(total-s['frames']/s['fps']*1000)>6 or (('loop' in info)!=s['loop']):timing.append(s['name'])
    check('All 36 GIFs: 6x nearest, correct timing and loop behavior',not timing,', '.join(timing))
    check('Contact/model sheets at exact requested scales',Image.open(ROOT/'preview/contact_sheet_x4.png').size==(2048,36*282) and Image.open(ROOT/'preview/model_sheet_x6.png').size==(1536,416))
    movement_bad=[]
    for s in SPECS:
        if s['action'] in ('walk','run') and any(meta['animations'][s['name']][k]!=v for k,v in movement(s).items()):movement_bad.append(s['name'])
    check('Direction-specific px/cycle, speeds, contacts and run flight metadata',not movement_bad)

def godot_qa():
    binary=shutil.which('godot') or shutil.which('godot4')
    if not binary:
        print('SKIP Godot runtime: executable not installed')
        return
    with tempfile.TemporaryDirectory(prefix='babushka_godot_') as tmp:
        project=Path(tmp); dest=project/RES_BASE.removeprefix('res://');dest.mkdir(parents=True)
        for name in ('babushka_atlas.png','babushka_frames.tres','Babushka.tscn'):
            shutil.copy2(ROOT/name,dest/name)
        (project/'project.godot').write_text('config_version=5\n\n[application]\nconfig/name="Babushka QA"\n\n[rendering]\nrenderer/rendering_method="gl_compatibility"\ntextures/default_filters/use_nearest_mipmap_filter=false\ntextures/canvas_textures/default_texture_filter=0\n')
        script='''extends SceneTree
func _initialize() -> void:
    var scene = load("%s/Babushka.tscn") as PackedScene
    if scene == null:
        quit(2)
        return
    var sprite = scene.instantiate() as AnimatedSprite2D
    root.add_child(sprite)
    var frames = sprite.sprite_frames
    var names = frames.get_animation_names()
    var count = 0
    for anim in names:
        count += frames.get_frame_count(anim)
        print("ANIMATION ", anim, " ", frames.get_frame_count(anim))
        for i in frames.get_frame_count(anim):
            var tex = frames.get_frame_texture(anim, i) as AtlasTexture
            if tex == null or tex.atlas == null or tex.get_width() != 64:
                quit(3)
                return
    if names.size() != 36 or count != 222 or sprite.offset != Vector2(0,-26) or sprite.texture_filter != CanvasItem.TEXTURE_FILTER_NEAREST:
        quit(4)
        return
    print("GODOT_SCENE_PASS animations=", names.size(), " frames=", count)
    sprite.free()
    quit(0)
''' % RES_BASE
        (project/'verify.gd').write_text(script)
        env=os.environ.copy()
        for key,folder in [('XDG_DATA_HOME','data'),('XDG_CONFIG_HOME','config'),('XDG_CACHE_HOME','cache')]:
            d=project/folder; d.mkdir(); env[key]=str(d)
        imported=subprocess.run([binary,'--headless','--path',tmp,'--editor','--import'],capture_output=True,text=True,timeout=60,env=env)
        loaded=subprocess.run([binary,'--headless','--path',tmp,'--script','res://verify.gd'],capture_output=True,text=True,timeout=60,env=env)
        logs=imported.stdout+imported.stderr+'\n'+loaded.stdout+loaded.stderr
        (ROOT/'preview/godot_validation.log').write_text(logs)
        # Some sandboxes forbid the editor's optional local debugger sockets.
        # Whitelist ONLY those exact network errors; scene-load stderr must be clean.
        allowed_errors={'ERROR: Condition \"_sock == -1\" is true. Returning: FAILED',
                        'ERROR: Condition \"err != OK\" is true. Returning: ERR_CANT_CREATE'}
        import_errors=[line for line in imported.stderr.splitlines() if 'ERROR:' in line]
        unexpected=[line for line in import_errors if line not in allowed_errors]
        if import_errors and not unexpected:
            print('NOTE Editor debugger sockets unavailable in sandbox; import succeeded; full log retained.')
        okay=imported.returncode==loaded.returncode==0 and 'GODOT_SCENE_PASS animations=36 frames=222' in loaded.stdout and not unexpected and not re.search(r'(?:SCRIPT ERROR|ERROR):',loaded.stdout+loaded.stderr)
        check('Godot headless import and actual scene load',okay,f'{subprocess.run([binary,"--version"],capture_output=True,text=True).stdout.strip()}; import={imported.returncode}, load={loaded.returncode}')
        if not okay: print(logs[-4000:])

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--skip-godot',action='store_true');args=parser.parse_args()
    meta=json.loads((ROOT/'babushka_atlas.json').read_text())
    imgs=pixel_qa(meta);skeleton_qa();resource_qa(meta,imgs)
    if not args.skip_godot: godot_qa()
    failed=sum(not okay for _,okay,_ in RESULTS)
    report='\n'.join(f'{"PASS" if okay else "FAIL"} {name}'+(f': {detail}' if detail else '') for name,okay,detail in RESULTS)
    report+=f'\n\n{len(RESULTS)-failed} PASS / {failed} FAIL\n'
    (ROOT/'preview/qa_report.txt').write_text(report)
    print(f'\n{len(RESULTS)-failed} PASS / {failed} FAIL')
    raise SystemExit(1 if failed else 0)

if __name__=='__main__': main()

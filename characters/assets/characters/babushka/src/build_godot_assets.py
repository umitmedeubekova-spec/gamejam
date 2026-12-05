#!/usr/bin/env python3
"""Pack rendered frames into a Godot 4 SpriteFrames resource and previews."""
import json
from PIL import Image, ImageDraw
from build_babushka import ROOT, FRAMES, SPECS, PAL, sheet, font, Character

# Change this single constant if the asset directory moves inside res://.
RES_BASE = 'res://assets/characters/babushka'

def movement(spec):
    stride = 6 if spec['action']=='walk' else 9
    projection = .34 if spec['direction'] in ('front','back') else 1.
    cycle = stride*2*projection
    return dict(footstep_frames=[0,4], stride_world_px=stride,
                world_px_per_cycle=stride*2, px_per_cycle=round(cycle,3),
                recommended_speed_px_s=round(cycle*spec['fps']/spec['frames'],3),
                projection_forward=projection, flight_frames=[3,7] if spec['action']=='run' else [])

def build():
    atlas=Image.new('RGBA',(512,len(SPECS)*64))
    lines=[f'[gd_resource type="SpriteFrames" load_steps={sum(s["frames"] for s in SPECS)+2} format=3]',
           '',f'[ext_resource type="Texture2D" path="{RES_BASE}/babushka_atlas.png" id="1_atlas"]','']
    resources={}; animations={}
    for row,s in enumerate(SPECS):
        refs=[]
        for col in range(s['frames']):
            im=Image.open(FRAMES/f"{s['name']}_{col:02}.png")
            atlas.paste(im,(col*64,row*64))
            rid=f'Atlas_{row:02}_{col}'
            refs.append(rid)
            lines.extend([f'[sub_resource type="AtlasTexture" id="{rid}"]',
                          'atlas = ExtResource("1_atlas")',
                          f'region = Rect2({col*64}, {row*64}, 64, 64)',
                          'filter_clip = true',''])
        resources[s['name']]=refs
        meta=dict(row=row,frames=s['frames'],fps=s['fps'],loop=s['loop'],priority=s['priority'])
        if s['action'] in ('walk','run'): meta.update(movement(s))
        if s['action']=='push': meta['impact_frame']=2
        if s['action']=='sit':
            meta['seat_height_px']=15
            character=Character(s,0)
            seat=character.project(character.hip)
            meta['seat_surface_offset_from_anchor_px']=[seat[0]-32,seat[1]-58]
        animations[s['name']]=meta
    atlas.save(ROOT/'babushka_atlas.png',optimize=True)
    lines.extend(['[resource]','animations = [{'])
    for index,s in enumerate(SPECS):
        if index: lines.append('}, {')
        lines.append('"frames": [{')
        for i,rid in enumerate(resources[s['name']]):
            if i: lines.append('}, {')
            lines.extend(['"duration": 1.0,',f'"texture": SubResource("{rid}")'])
        lines.extend([ '}],',f'"loop": {str(s["loop"]).lower()},',
                      f'"name": &"{s["name"]}",',f'"speed": {float(s["fps"])}'])
    lines.extend(['}]',''])
    (ROOT/'babushka_frames.tres').write_text('\n'.join(lines))
    scene=f'''[gd_scene load_steps=2 format=3]

[ext_resource type="SpriteFrames" path="{RES_BASE}/babushka_frames.tres" id="1_frames"]

[node name="Babushka" type="AnimatedSprite2D"]
texture_filter = 1
sprite_frames = ExtResource("1_frames")
animation = &"idle_front"
autoplay = "idle_front"
centered = true
offset = Vector2(0, -26)
'''
    (ROOT/'Babushka.tscn').write_text(scene)
    metadata=dict(schema_version=1,frame_size=[64,64],anchor=[32,58],
                  atlas_size=list(atlas.size),columns=8,animation_count=len(SPECS),
                  total_frames=sum(s['frames'] for s in SPECS),palette_colors=len(PAL),
                  res_base=RES_BASE,recommended_hitbox_radius_px=7,
                  seat_height_px=15,seat_height_world=16,
                  floor_anchor_note='Node origin is atlas pixel (32,58); soles approximately y=57.',
                  projection=dict(height=.94,forward=.34,lateral_depth_profile=.102),
                  gameplay=dict(aura_damage_per_second=4,contact_push=True,
                                courtesy_aura_duration_s=10,dialogue=['Тұр, балам, орын бер!','Жол бер, жаным!']),
                  animations=animations)
    (ROOT/'babushka_atlas.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')
    sheet(SPECS).save(ROOT/'preview/contact_sheet_x4.png',optimize=True)
    # One shared indexed palette, no GIF colour quantization / dithering.
    bg=(113,117,124)
    colors=[bg]+[rgba[:3] for rgba in PAL.values()]
    gif_palette=[v for rgb in colors for v in rgb]+[0]*(768-len(colors)*3)
    palette_im=Image.new('P',(1,1)); palette_im.putpalette(gif_palette)
    for s in SPECS:
        frames=[]
        for col in range(s['frames']):
            im=Image.open(FRAMES/f"{s['name']}_{col:02}.png")
            neutral=Image.new('RGB',(64,64),bg); neutral.paste(im,mask=im.getchannel('A'))
            frame=neutral.resize((384,384),Image.Resampling.NEAREST).quantize(palette=palette_im,dither=Image.Dither.NONE)
            frames.append(frame)
        # Cumulative rounding limits total timing error to at most 5 ms.
        ends=[round(i*100/s['fps'])*10 for i in range(len(frames)+1)]
        durations=[b-a for a,b in zip(ends,ends[1:])]
        kwargs=dict(save_all=True,append_images=frames[1:],duration=durations,optimize=False,disposal=2)
        if s['loop']: kwargs['loop']=0
        frames[0].save(ROOT/'preview'/f"{s['name']}.gif",**kwargs)
    # Native-size crowd readability preview; it is deliberately NOT scaled up.
    out=Image.new('RGB',(640,192),(73,83,96)); d=ImageDraw.Draw(out)
    for i in range(25):
        direction=('back','left','front','right')[i%4]
        action='walk' if i%3 else 'idle'
        spec=next(s for s in SPECS if s['name']==f'{action}_{direction}')
        im=Image.open(FRAMES/f"{spec['name']}_{i%spec['frames']:02}.png")
        x=5+(i%10)*61; y=(i//10)*58
        out.paste(im,(x,y),im)
    out.save(ROOT/'preview/readability_100_percent.png')
    print(f'Packed {len(SPECS)} animations / {sum(s["frames"] for s in SPECS)} frames; atlas {atlas.width}x{atlas.height}')

if __name__=='__main__': build()

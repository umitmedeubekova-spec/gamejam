"""Write a drop-in scene for each realistic character (shared controller)."""

import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIG = {
    "student": "idle_phone",
    "commuter": "read_paper",
    "grandmother": "shove",
    "schoolboy": "volume_max",
    "toddler": "cry",
    "player": "use_powerbank",
    "crowd": "annoyed",
}

SCENE = '''[gd_scene load_steps=4 format=3]

[ext_resource type="Script" path="res://assets/characters_real/real_actor.gd" id="1_script"]
[ext_resource type="SpriteFrames" path="res://assets/characters_real/{c}/{c}_frames.tres" id="2_frames"]

[sub_resource type="RectangleShape2D" id="RectangleShape2D_feet"]
size = Vector2(16, 10)

[node name="{Name}" type="CharacterBody2D"]
motion_mode = 1
script = ExtResource("1_script")
signature_action = &"{sig}"

[node name="AnimatedSprite2D" type="AnimatedSprite2D" parent="."]
offset = Vector2(0, -32)
sprite_frames = ExtResource("2_frames")
animation = &"idle"

[node name="CollisionShape2D" type="CollisionShape2D" parent="."]
position = Vector2(0, -5)
shape = SubResource("RectangleShape2D_feet")
'''


def write(character, sig):
    path = os.path.join(ROOT, "assets", "characters_real", character,
                        "%s.tscn" % character)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(SCENE.format(c=character, Name=character.capitalize(),
                              sig=sig))
    print("wrote", os.path.relpath(path, ROOT))


def main():
    for character, sig in SIG.items():
        write(character, sig)


if __name__ == "__main__":
    main()

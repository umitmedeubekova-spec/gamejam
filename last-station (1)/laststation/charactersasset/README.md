# Almaty metro — 32×40 pixel-art character sheets (Godot 4)

Five playable/encounterable characters for a 2D top-down 3/4-view comedy
survival game set in a crowded Almaty metro car at rush hour:

* **`student`** — the exhausted Kazakh university student (the player): messy black
  hair, purple eye bags, navy hoodie, red sneakers, giant cyan-LED headphones,
  an overstuffed olive backpack.
* **`grandmother`** — the әже: short, wide, floral red headscarf, brass wire
  glasses, burgundy ankle-length coat, beige socks, black orthopedic shoes, a
  checkered trolley bag and a cane.
* **`schoolboy`** — the cocky 14-year-old: backwards black cap, sunglasses pushed
  up on the forehead, orange oversized hoodie, baggy light-blue jeans, white
  high-tops with neon-green laces, and a giant neon-green bluetooth speaker on
  his shoulder that is the loudest damage source in the carriage.
* **`toddler`** — the crying two-year-old: two thirds the height of everyone
  else with a gigantic head, fluffy brown ushanka with ear flaps and two
  pompoms, rosy 2×2 cheeks, huge shiny eyes, bright yellow padded snowsuit with
  the arms stuck out sideways, red mittens on a string and tiny blue boots. The
  tears spray like fountains — he is the noise threat.
* **`commuter`** — the crowd filler: a generic tired commuter, muted brown
  jacket, navy trousers, flat cap, mustache and a folded newspaper (variant C of
  the crowd base). His clothes are role-named colour slots, so the other seven
  colourways are a six-line palette swap — see `tools/crowd_palette.py`.

Each character lives in its own folder under `assets/characters/` and follows
the same grid: 32 × 40 frames, one row per animation, feet on the
bottom pixel row, transparent background, 1 px darkened-hue outline, flat
2-tone shading + one highlight cluster, light from the top-left. No
anti-aliasing anywhere: alpha is strictly 0 or 255.

## Layout

```
assets/characters/
  student/
    student_sheet.png        192 × 1080   (6 × 27 frames)
    student_frames.tres      SpriteFrames, 27 animations / 126 frames
    student.tscn             CharacterBody2D + AnimatedSprite2D + foot collider
    student.gd               walk / crouch / sit / emote controller
  grandmother/
    grandmother_sheet.png    192 × 840    (6 × 21 frames)
    grandmother_frames.tres  SpriteFrames, 21 animations / 93 frames
    grandmother.tscn         CharacterBody2D + AnimatedSprite2D + foot collider
    grandmother.gd           walk / crouch / sit / shove / scold controller
  schoolboy/
    schoolboy_sheet.png      256 × 800    (8 × 20 frames)
    schoolboy_frames.tres    SpriteFrames, 20 animations / 90 frames
    schoolboy.tscn           CharacterBody2D + AnimatedSprite2D + foot collider
    schoolboy.gd             walk / crouch / sit / attack / emote controller
  toddler/
    toddler_sheet.png        192 × 720    (6 × 18 frames)
    toddler_frames.tres      SpriteFrames, 18 animations / 84 frames
    toddler.tscn             CharacterBody2D + AnimatedSprite2D + foot collider
    toddler.gd               waddle / cry / crouch / sit / emote controller
  commuter/
    commuter_sheet.png       192 × 760    (6 × 19 frames)
    commuter_frames.tres     SpriteFrames, 19 animations / 80 frames
    commuter.tscn            CharacterBody2D + AnimatedSprite2D + foot collider
    commuter.gd              walk / crouch / sit / phone / emote controller
assets/characters64/          second set: the same cast in 64 × 64 frames
  student/ … commuter/
      <name>_sheet.png       64 px cells (384 wide, 512 for the schoolboy)
      <name>_frames.tres     same rows/animations, 64 × 64 AtlasTexture cells
      <name>.tscn            AnimatedSprite2D offset (0, -32), 2x foot collider
      <name>.gd              copy of that character's controller
preview/
  student/…  grandmother/…  schoolboy/…  toddler/…  commuter/…
                             sheet@3x.png + one strip per row
tools/                       generators + headless validator
project.godot                nearest filtering, 640 × 360, student scene as main
```

## Using a character in Godot

1. Copy `assets/characters/<name>/` into your project (or open this folder).
2. Add `<name>.tscn` — the frames resource is already assigned.
3. For your own node: the frame is 32 × 40 with the feet on the **bottom row**,
   so offset the `AnimatedSprite2D` by `(0, -20)` to put the origin on the floor.
4. Keep texture filtering off (`Rendering → Textures → Canvas Textures →
   Default Texture Filter = Nearest`; this project already sets it).

`SpriteFrames` frames are `AtlasTexture` sub-resources cut from the sheet, which
is the format Godot's own sprite-sheet importer writes. Every animation loops
(the brief asked for clean loops), so one-shot clips are timed by the controller
(frame count ÷ fps) instead of `animation_finished`; turn loop off on the
one-shots in the SpriteFrames panel if you prefer the signal.

`walk_side` faces **right**: set `flip_h = true` to walk left. The grandmother
has a single `walk` row (front view) which her controller uses for every
direction, flipping for horizontal movement.

The sheet width follows the longest row, so it is 6 columns for the student and
grandmother and 8 for the schoolboy (`dance` has 8 frames). Frame `i` of a row
is always at `x = i * 32, y = row * 40`, so the `AtlasTexture` regions are the
same either way.

## Student animations (row order, left → right)

| # | Animation | Frames | FPS | Beats |
| --- | --- | --- | --- | --- |
| 1 | `idle` | 4 | 6 | train sway, hitches the strap, slow blink |
| 2 | `idle_tense` | 4 | 5 | clenched jaw, raised shoulders, twitch, sweat |
| 3 | `idle_panic` | 6 | 8 | bloodshot eyes, trembling, steam from the ears |
| 4 | `walk_down` | 6 | 10 | toward camera, backpack hugged to the chest |
| 5 | `walk_up` | 6 | 10 | away from camera, pack fills the back |
| 6 | `walk_side` | 6 | 10 | profile right, hand on the strap, hunched |
| 7 | `dash_squeeze` | 4 | 12 | turns sideways, slides through, exhale |
| 8 | `hurt` | 3 | 8 | flinch, angry mark + 2 stars, leaning back |
| 9 | `headphones_failing` | 4 | 6 | LEDs go red, wince, hand over the cup |
| 10 | `eat_chocolate` | 5 | 6 | gold bar, unwrap, bite, sparkle eyes, hearts |
| 11 | `use_powerbank` | 4 | 6 | cable in, charge bar ticks up, relief |
| 12 | `victory_exit` | 6 | 8 | anticipation, jump with arms up, confetti |
| 13 | `meltdown_lose` | 6 | 6 | blank stare, knees buckle, soul puff, flag |
| 14 | `crouch_down` | 4 | 8 | anticipation, knees bend, low squat + dust |
| 15 | `crouch_idle` | 4 | 5 | squat, pack as a shield, hands on the cups |
| 16 | `crouch_walk_down` | 6 | 10 | duck-walk toward camera, pack overhead |
| 17 | `crouch_walk_side` | 6 | 10 | duck-walk in profile, hand on the floor |
| 18 | `crouch_hurt` | 3 | 8 | flinch in the squat, hides under the pack |
| 19 | `stand_up` | 4 | 8 | pushes off the knees, groan, hitches the strap |
| 20 | `sit_down` | 4 | 7 | turns, drops onto the seat, pack onto the lap |
| 21 | `sit_front_idle` | 4 | 5 | facing the aisle, nodding off, tiny "z" |
| 22 | `sit_side_idle` | 4 | 5 | profile, phone scrolling, blue face light |
| 23 | `sit_sleep` | 6 | 4 | head drops and snaps back, drool, dimmed LEDs |
| 24 | `sit_panic` | 4 | 8 | twitching eye, knee bouncing, steam |
| 25 | `sit_offer_seat` | 5 | 6 | notices, hesitates, jumps up, open palm |
| 26 | `earthquake_react` | 4 | 8 | grips a handrail, shakes 1–2 px, pack swings |
| 27 | `blackout_react` | 4 | 5 | dimmed body, cyan LEDs, phone flashlight |

Palette: 22 colours (17 base + 5 outline hues). Keys: **WASD/arrows** move,
**Shift** dash, **C** crouch, **Space** sit, **E/P/F/H/Q/B/V/M/O** emotes.

## Grandmother animations (row order, left → right)

| # | Animation | Frames | FPS | Beats |
| --- | --- | --- | --- | --- |
| 1 | `idle_suspicious` | 4 | 5 | glances left/right, adjusts the scarf, squints, sniffs |
| 2 | `walk` | 6 | 9 | tiny shuffling steps, bag swings, cane taps |
| 3 | `shove` | 6 | 12 | winds up, swings the bag like a club, impact, smug nod |
| 4 | `scold` | 4 | 8 | wagging finger, mouth wide, speech marks, angled brows |
| 5 | `demand_seat` | 4 | 6 | jabs the cane at a seat, points at herself, foot tap |
| 6 | `offended` | 4 | 5 | arms crossed, turns away, storm cloud, one eye peeks |
| 7 | `sit_happy` | 6 | 6 | lowers with a groan, seeds out, cracks one, sparkles |
| 8 | `stumble` | 4 | 8 | train jolts, flails, grabs the cane, angry glare |
| 9 | `earthquake_react` | 4 | 8 | clings to the rail, scarf flying, eyes closed |
| 10 | `blackout_react` | 4 | 5 | dark, only the lens glint, then a pixel flashlight |
| 11 | `crouch_down` | 4 | 8 | bends slowly, hand on the lower back, groaning |
| 12 | `crouch_idle` | 4 | 5 | squatting by the bag, rummaging, handkerchief |
| 13 | `crouch_pick_up` | 5 | 7 | picks up the apple, wags a finger, stands triumphant |
| 14 | `stand_up` | 4 | 7 | pushes up on the cane, back cracks, dramatic sigh |
| 15 | `sit_down` | 4 | 7 | backs up, feels for the seat with the cane, plops |
| 16 | `sit_front_idle` | 4 | 5 | upright, cane between the knees, stern sweep |
| 17 | `sit_side_idle` | 4 | 5 | profile, bag on the lap, peeling an egg, humming |
| 18 | `sit_scold` | 4 | 8 | seated, leans in, finger wag, mouth wide |
| 19 | `sit_eat_seeds` | 6 | 6 | cracks seeds, shells into a paper cone, nods |
| 20 | `sit_doze` | 4 | 4 | chin on chest, one hand on the bag, eye cracks open |
| 21 | `sit_offended` | 4 | 5 | refuses the seat, arms crossed, head turned, cloud |

Palette: 21 colours (15 base + 6 outline hues). Keys: **WASD/arrows** move,
**Shift** crouch, **Space** sit, **E** shove, **R** scold, **T** demand seat,
**G** offended, **Q/B/Z** reactions, **C/V/X** seated bits, **F** pick up.

## Schoolboy animations (row order, left → right)

| # | Animation | Frames | FPS | Beats |
| --- | --- | --- | --- | --- |
| 1 | `idle_bob` | 4 | 6 | nods to the beat, shoulders bounce, EQ bars rise and fall |
| 2 | `walk_dance` | 6 | 9 | swaggering bouncy walk, free hand snapping, note pixels |
| 3 | `boombox_up` | 4 | 6 | grins, lifts the speaker overhead, red warning pixels |
| 4 | `volume_max` | 6 | 12 | speaker shaking overhead, 3 ring sizes, EQ full red, eyes shut |
| 5 | `dance` | 8 | 10 | kick, heel spin, freeze with the speaker, fist pump |
| 6 | `startled` | 3 | 8 | eyes wide, the speaker slips, scrambles, sweat drops |
| 7 | `smirk` | 4 | 5 | slow grin, sunglasses down, thumbs up, tooth sparkle |
| 8 | `earthquake_react` | 4 | 8 | hugs the speaker, eyes wide, legs shaking |
| 9 | `blackout_react` | 4 | 5 | only the EQ glows, confused look, sheepish volume down |
| 10 | `crouch_down` | 4 | 8 | drops into a hip-hop squat, speaker to the floor |
| 11 | `crouch_idle` | 4 | 5 | low squat bobbing, one hand on the speaker, small rings |
| 12 | `crouch_dance` | 6 | 9 | kazachok squat kicks, hand wave, notes |
| 13 | `crouch_hide` | 4 | 6 | ducks behind the speaker, cap and wide eyes only |
| 14 | `stand_up` | 4 | 7 | bounces up with a fist pump, speaker back on the shoulder |
| 15 | `sit_down` | 4 | 7 | flops onto the invisible seat, legs wide, speaker on the lap |
| 16 | `sit_front_idle` | 4 | 5 | slouched, legs spread, speaker on the lap, nodding |
| 17 | `sit_side_idle` | 4 | 5 | profile, foot tapping, phone scrolling, smug |
| 18 | `sit_volume_max` | 6 | 10 | seated, speaker overhead, rings expanding, legs drumming |
| 19 | `sit_startled` | 3 | 8 | jolts in the seat, hugs the speaker, sweat drops |
| 20 | `sit_smirk` | 4 | 5 | leans back, arm along the seat, sunglasses down, sparkle |

Palette: 22 colours (16 base + 6 outline hues). Keys: **WASD/arrows** move,
**Shift** crouch, **Space** sit, **E** attack (`boombox_up` → `volume_max`),
**R** dance, **T** smirk, **F** startled, **Q/B** reactions, **C/X** crouch
bits, **V/Z/G** seated bits.

His controller is the only one with a damage hook: `attack()` plays the two-clip
chain and emits **`volume_max_hit`** the moment `volume_max` starts —
pair it with `loud_damage_radius` (default 96 px) for your crowd damage, and use
`volume_max_done` when the rings have faded. `sit_volume_max` opens the same
window while seated.

## Toddler animations (row order, left → right)

| # | Animation | Frames | FPS | Beats |
| --- | --- | --- | --- | --- |
| 1 | `idle_sniffle` | 4 | 6 | sniffles, rubs one eye with a mitten, trembling lip, a tear rolls |
| 2 | `waddle` | 6 | 9 | wobbly steps, arms out, body bob, a stumble on frame 4 |
| 3 | `cry_loud` | 6 | 10 | mouth a dark oval, eyes squeezed, two fountains, sound rings |
| 4 | `tantrum` | 6 | 11 | on his back, legs kicking, fists pounding, hat slipping, dust |
| 5 | `hiccup` | 4 | 7 | body jumps, a star pops above the head, big wet eyes |
| 6 | `calm_peek` | 4 | 5 | silent, only one eye and the hat peek past the frame edge |
| 7 | `scared_hold` | 4 | 7 | hugs a pole with arms and legs, wide eyes, tremor lines |
| 8 | `earthquake_react` | 4 | 8 | clings harder, cries, hat falls over the eyes |
| 9 | `blackout_react` | 4 | 5 | dark body, glowing wet eyes, little hands reaching up |
| 10 | `crouch_down` | 4 | 8 | plops into a squat, then onto the bottom, surprised "oh" |
| 11 | `crouch_idle` | 4 | 5 | squatting, poking the floor with a mitten, sniffling |
| 12 | `crouch_cry` | 6 | 9 | squatting, rubbing both eyes, fountains, rings, bouncing |
| 13 | `stand_up` | 4 | 7 | rocks forward, pushes up, wobbles, tiny proud face |
| 14 | `sit_down` | 4 | 7 | climbs onto the invisible seat, wiggles, boots dangling |
| 15 | `sit_front_idle` | 4 | 5 | legs swinging in the air, hat crooked, sniffles |
| 16 | `sit_side_idle` | 4 | 5 | profile, legs dangling, toy bear, sleepy eyes |
| 17 | `sit_cry_loud` | 6 | 10 | head thrown back, mouth wide, fountains, rings, legs kicking |
| 18 | `sit_sleep` | 6 | 4 | nodding off, drool bubble, hat sliding, "Zzz", aura gone |

Palette: 22 colours (16 base + 6 outline hues). Keys: **WASD/arrows** waddle,
**Shift** crouch, **Space** sit, **E** cry (toggles the looped noise clip),
**R** tantrum, **T** hiccup, **F** peek, **G** scared hold, **Q/B** reactions,
**X** sleep.

His controller is the noise threat: `start_cry()` loops the right cry clip for
his current stance (`cry_loud` / `crouch_cry` / `sit_cry_loud`), emits
`cry_started`, and stops on `stop_cry()` or as soon as he waddles away. Sitting
quietly for `sleep_after` seconds puts him into `sit_sleep` and drops the aura.

## Commuter animations (row order, left → right)

| # | Animation | Frames | FPS | Beats |
| --- | --- | --- | --- | --- |
| 1 | `idle_phone` | 4 | 6 | thumb scrolling, blue screen, small head bob, a blink |
| 2 | `idle_hold` | 4 | 5 | holds the handrail overhead, sways with the train |
| 3 | `idle_yawn` | 4 | 3 | big yawn, one arm stretches, rubs an eye, slumps back |
| 4 | `walk` | 6 | 9 | hurried walk in profile, head down, paper swinging |
| 5 | `push_stumble` | 4 | 8 | bumped, loses balance, arm flails, a small "!" |
| 6 | `annoyed` | 4 | 5 | rolls his eyes, grey exhale, shoulders drop, "…" |
| 7 | `scared_hold` | 4 | 7 | both hands on a pole, wide eyes, shaking 1 px |
| 8 | `flashlight` | 4 | 6 | blackout: phone up, pale cone of light, worried look |
| 9 | `earthquake_react` | 4 | 8 | grips the rail, shakes, coat tail flutters, motion lines |
| 10 | `crouch_down` | 4 | 8 | bends to the shoelace, bag slides forward |
| 11 | `crouch_idle` | 4 | 5 | squatting, tugging the lace, glances up |
| 12 | `crouch_scared` | 4 | 6 | ducks low, hands over the head, eyes shut |
| 13 | `stand_up` | 4 | 7 | pushes off the knees, straightens, adjusts the coat |
| 14 | `sit_down` | 4 | 7 | turns and sits on the invisible seat, paper on the lap |
| 15 | `sit_phone` | 4 | 5 | thumb scrolling, screen glow, knee bouncing |
| 16 | `sit_sleep` | 6 | 4 | head drops and snaps back, drool, "Zzz", cap tilts |
| 17 | `sit_read` | 4 | 5 | reads the broadsheet, eyes move, turns the page |
| 18 | `sit_annoyed` | 4 | 5 | glares at a loud neighbour, covers one ear, puff + "…" |
| 19 | `sit_flashlight` | 4 | 6 | blackout: phone flashlight, cone, nervous glance |

Palette: 22 colours (16 base + 6 outline hues). Keys: **WASD/arrows** walk,
**Shift** crouch, **Space** sit, **E** yawn, **R** annoyed, **T** scared hold,
**F/B** flashlight, **Q** earthquake, **Z/X** seated bits.

**Palette swap**: every material is a role (`coat`, `coat_hi`, `coat_sh`,
`pants`, `hair`, `accent`), so a variant is the `COLOURWAY` dict at the top of
`tools/crowd_palette.py`. All eight crowd colourways are listed there — office
grey, grocery green, denim blue, safety orange, hoodie grey, black tracksuit,
lilac hijab — so recolouring the crowd is a six-line edit. The hat, bag and
accessory silhouettes are modelled for variant C (flat cap, newspaper,
briefcase-sized bag, mustache); the other variants need their own prop parts.

## The 64 × 64 backup set (`assets/characters64/`)

Every character is also delivered a second time in square 64 × 64 frames. The
32 × 40 art is upscaled with a crisp 1.6× nearest-neighbour pass — no blending,
no anti-aliasing, the 22-colour palette untouched — kept in proportion (51 px
wide) and centred in the square frame, with the feet still on the bottom row.

* Frame: 64 × 64, sheet = 6 columns × rows (the schoolboy's 8-frame `dance` row
  still sets his 512 px width).
* Sprites use `offset = Vector2(0, -32)` (feet on the frame bottom) and a foot
  collider of 40 × 20 at `(0, -10)` — everything is 1.6× larger in world units.
* Same animation names, frame counts and FPS as the 32 × 40 set, so a scene can
  swap `<name>.tscn` for the 64 version without touching code.
* Because 1.6 is not an integer, some colour blocks land on 1 px and some on
  2 px. That is the trade-off for an exactly square 64 × 64 sheet; the 32 × 40
  set stays the pixel-perfect reference.

```bash
python3 tools/gen_hd_set.py     # rebuild all five 64 x 64 folders
```

The validator checks both sets (`student64` … `commuter64`) for 64 × 64 atlas
cells, plus the same clip counts, scene offsets and state calls.

## Realistic 64 × 64 cast

The chibi style could not be "upgraded" in place, so the whole cast is drawn at
native 64 × 64 (`assets/characters_real/`), one folder per character, with the
same rig and palette rules:

* One parameterised rig (`tools/real_rig.py`): heights, torso depth, head size,
  stride scale and accessories are data, so every character animates the same
  way but keeps its own proportions.
* The 8-frame walk comes from a single foot's trajectory shifted half a cycle,
  so knees bend, hips bob, the head counter-bobs by half and the free arm swings
  against the leading leg. Idle breathes and shifts weight, with one blink.
* 25–34 colour muted palettes, 3–4 shade levels per material, silhouette-only
  outline. Outline and luminance maps are generated from the palette keys
  (`outline_map`), so adding a character means adding colours, not tables.

| Character | Build | Signature clip |
| --- | --- | --- |
| student | 6 heads, hoodie, backpack | `idle_phone` — phone at chest, thumb scroll |
| commuter | 6 heads, long coat, flat cap | `read_paper` — turns a page |
| grandmother | 6 heads, long coat, floral scarf, glasses, cane, checkered trolley | `shove` — bag swing |
| schoolboy | 5 heads, puffer, red cap, yellow pack + strap | `shout` — sound arcs |
| toddler | 3.7 heads, snowsuit, fur ushanka | `cry` — tears, wailing mouth |
| player | 7 heads, navy hoodie, giant headphones, red sneakers, olive pack | `use_powerbank` — charge bar ticks up |
| crowd | 7.4 heads, brown jacket, flat cap, reading glasses, newspaper | `annoyed` — eye roll + exhale |

The player is the five-view character: FRONT, FRONT-3/4, SIDE, BACK-3/4 and
BACK across 36 clips (236 frames, 512 × 2304), with crouch and sit sets, five
reactions and both train events. Build it with `python3 tools/real_player.py`.

The grandmother is the second five-view character: 31 clips (204 frames,
512 × 1984) with walks, shoves, scolds, both train events, and crouch and sit
sets. Build her with `python3 tools/real_azhe.py`. Both sheets also carry the
four aliases (`idle`, `walk_side`, `walk_side_left`, signature) the shared
`real_actor.gd` controller and the validators expect; the rest of the cast ships
just those four.

Each folder also holds a drop-in `CharacterBody2D` scene sharing one controller
(`assets/characters_real/real_actor.gd`): left/right walks in the side view, the
sprite flips for the other direction, and Enter plays the character's signature
clip. The sprite is offset `(0, -32)` so the node origin sits on the floor.

### Crowd base — 24 rows, variant C

`assets/characters_real/crowd/` is the generic commuter at 56 px: the brown
jacket, flat cap, mustache, reading glasses and folded newspaper of variant C,
redrawn at 7.4 heads with FRONT, BACK and SIDE views. The six swappable
materials stay role-named in `tools/crowd_base_palette.py` (`coat`, `coat_hi`,
`coat_sh`, `pants`, `hair`, `accent`), so the other seven colourways remain a
six-line `COLOURWAY` edit; the cap, glasses and paper are the C-specific props.

| # | Animation | Frames | FPS | Beats |
| --- | --- | --- | --- | --- |
| 1 | `idle_front` | 6 | 6 | phone scroll with blue chin light, rail grip, yawn, watch check |
| 2 | `idle_back` | 6 | 6 | the same idle cycle from behind, phone glow spilling past the hip |
| 3 | `idle_side` | 6 | 6 | profile phone, raised hand on the rail, yawn, watch |
| 4 | `walk_front` | 8 | 8 | hurried walk toward camera, rolled paper swinging |
| 5 | `walk_back` | 8 | 8 | away from camera, shoulder bob, paper at the hand |
| 6 | `walk_side` | 8 | 8 | profile right, head down, 8-frame stride |
| 7 | `push_stumble` | 6 | 8 | bumped, arms flail, catches himself, annoyed exhale |
| 8 | `annoyed` | 6 | 5 | eye roll, shoulders drop, two puffs and dots |
| 9 | `scared_hold` | 6 | 7 | both hands on a pole, wide eyes, 1 px tremble, sweat |
| 10 | `flashlight` | 6 | 6 | blackout, dim body, phone torch with a 14 px cone |
| 11 | `earthquake_react` | 6 | 8 | grips the rail, shakes, coat tail and motion lines |
| 12 | `crouch_scared` | 6 | 6 | ducks low, hands over the head, eyes squeezed |
| 13 | `crouch_down` | 6 | 8 | bends and drops into a deep squat, hand on the shoelace |
| 14 | `crouch_idle_front` | 6 | 5 | squatting, rummages in the coat pocket, glances up |
| 15 | `crouch_idle_back` | 6 | 5 | squat from behind, hands on the knees, small sways |
| 16 | `stand_up` | 6 | 7 | pushes off the knees, straightens, adjusts the coat |
| 17 | `sit_down` | 6 | 7 | knees bend, squat, drops onto the invisible seat |
| 18 | `sit_phone` | 6 | 5 | seated, thumb scrolling, screen glow, knee bounce |
| 19 | `sit_side_idle` | 6 | 5 | profile, newspaper on the lap, turns a page |
| 20 | `sit_back_idle` | 6 | 5 | seated from behind, sway, folded paper at the hip |
| 21 | `sit_sleep` | 8 | 4 | head drops and snaps back, drool, tilted cap, "Zzz" |
| 22 | `sit_read` | 6 | 5 | reads the broadsheet, eyes move, page turn |
| 23 | `sit_annoyed` | 6 | 5 | glares left, hand over the near ear, puff + dots |
| 24 | `sit_flashlight` | 6 | 6 | blackout, seated phone torch, 14 px cone, nervous glance |

24 clips / 152 frames on a 512 × 1536 sheet. The `.tres` also carries the
`idle` (front idle) and `walk_side_left` (mirrored side walk) aliases, so the
shared controller drops straight in; the other 22 rows are for crowd scenes.
Build it with `python3 tools/gen_crowd_base.py`.

```bash
python3 tools/real_student.py              # student sheet + .tres
python3 tools/gen_real_cast.py             # the other four sheets + .tres
python3 tools/gen_crowd_base.py            # 24-row crowd base sheet + .tres
python3 tools/gen_real_scenes.py           # one .tscn per character
python3 tools/make_gif.py --real --all 6   # GIFs -> preview_real/<character>/
godot --headless --path . --script tools/check_real.gd         # sheets + frames
godot --headless --path . --script tools/check_real_scenes.gd  # scenes
```

Code map: `tools/real_rig.py` (rig + hats, bag, pack, newspaper),
`tools/real_cast.py` (the four rigs and their signature clips),
`tools/real_student.py` (student rows), `tools/real_export.py` (sheet + frames),
`tools/human_palette.py` (all five palettes), `tools/crowd_base_palette.py` /
`crowd_base_parts.py` / `crowd_base_frames.py` (the 24-row crowd base).
Front/back walk rows are still side-view only: `walk_side` is mirrored for the
other direction.

## Pose rules that were kept for all five

* 32 × 40 frames, feet on the bottom row, identical design across all rows.
* Chibi: big head (≈ 40 % of standing height for the student, a little more for
  the short grandmother), 2–3 px eyes, silhouette readable at a glance.
* Crouch and sit keep the same head, clothes and palette; their last frame
  matches the first frame of the matching idle for clean transitions.
* Seat, bench and handrail are never drawn — the student sits on an invisible
  bench with the hips ~10 px above the floor and the grandmother matches him, so
  both line up with any bench sprite.
* 1 px outline in a darkened hue of the local colour (never pure black).
* No gore, no violence shown: the shove is a comedic bag swing.

## Regenerating / editing

```bash
python3 tools/gen_student_sheet.py        # student sheet + .tres + previews
python3 tools/gen_grandmother_sheet.py    # grandmother sheet + .tres + previews
python3 tools/gen_schoolboy_sheet.py      # schoolboy sheet + .tres + previews
python3 tools/gen_toddler_sheet.py        # toddler sheet + .tres + previews
python3 tools/gen_commuter_sheet.py       # commuter sheet + .tres + previews
python3 tools/gen_hd_set.py               # 64 x 64 backup set of all five
python3 tools/gen_crowd_base.py           # 24-row realistic crowd base
python3 tools/make_gif.py schoolboy dance # one looping GIF -> preview/<character>/<anim>.gif
python3 tools/make_gif.py --all          # one signature GIF per character
python3 tools/make_gif.py --all --hd     # the same clips from the 64 x 64 set

Shipped GIFs (transparent, looping) — one per character in each set:

| Character | 32 x 40 (6x) | 64 x 64 (2x) |
| --- | --- | --- |
| student | `preview/student/walk_side.gif` | `preview64/student/walk_side.gif` |
| grandmother | `preview/grandmother/shove.gif` | `preview64/grandmother/shove.gif` |
| schoolboy | `preview/schoolboy/dance.gif` | `preview64/schoolboy/dance.gif` |
| toddler | `preview/toddler/cry_loud.gif` | `preview64/toddler/cry_loud.gif` |
| commuter | `preview/commuter/annoyed.gif` | `preview64/commuter/annoyed.gif` |
godot --headless --path . --script tools/check_frames.gd   # validator
```

Everything is drawn procedurally, so changes are one-line edits:

* `tools/art_lib.py` — canvas, per-material outline pass, shared effects
  (student palette lives here).
* `tools/parts.py`, `tools/frames.py` — the student's body parts and 27 rows.
* `tools/azhe_palette.py`, `tools/azhe_parts.py`, `tools/azhe_frames.py` — the
  grandmother's palette, parts and 21 rows.
* `tools/boy_palette.py`, `tools/boy_parts.py`, `tools/boy_frames.py` — the
  schoolboy's palette, parts (cap, speaker, sound arcs) and 20 rows.
* `tools/tot_palette.py`, `tools/tot_parts.py`, `tools/tot_frames.py` — the
  toddler's palette, parts (ushanka, snowsuit, tear fountains) and 18 rows.
  His sitting rows are declared `airborne` in the generator because his boots
  deliberately never reach the floor.
* `tools/crowd_palette.py`, `tools/crowd_parts.py`, `tools/crowd_frames.py` —
  the commuter's role-named palette (plus the eight crowd colourways), parts
  (flat cap, coat, phone, newspaper, light cone) and 19 rows.
* `tools/crowd_base_palette.py`, `tools/crowd_base_parts.py`,
  `tools/crowd_base_frames.py` — the realistic 56 px crowd base: role-named
  palette, front/back/profile parts (cap, glasses, newspaper) and 24 rows.
* `tools/sheet_export.py` — PNG + `SpriteFrames` writer + previews + validation.

Notes: no palette contains a green for the student's charge bar (it uses the
LED cyan) nor pink hearts (red); the grandmother's charge bar equivalent is her
brass glasses; the schoolboy's warning pixels reuse the speaker's red EQ. Effects
(steam, confetti, seed shells, storm clouds, sound arcs, note pixels) are baked
into the frames.

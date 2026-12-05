class_name MenuState
extends RefCounted

## Survives the scene reload so the menu knows to fade in slowly when it
## comes back from the black screen.

static var slow_fade_in := false

## Atmosphere shown behind the menu. Picked at random on every menu load and
## never repeated back-to-back.
static var menu_mode := ""

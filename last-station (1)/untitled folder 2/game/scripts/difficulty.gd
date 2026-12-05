class_name Difficulty
extends RefCounted

## The four difficulty presets. The ids are written to the save file and drive
## the atmosphere presets in `world.gd` and the weather in `snow.gd`.

const EASY := "easy"
const MEDIUM := "medium"
const HARD := "hard"
const IMPOSSIBLE := "impossible"

const ALL := [EASY, MEDIUM, HARD, IMPOSSIBLE]


static func is_valid(mode: String) -> bool:
	return mode in ALL


## In-game clock time shown on the mode screens.
static func time_label(mode: String) -> String:
	match mode:
		EASY:
			return "12:00"
		MEDIUM:
			return "7:00"
		HARD:
			return "18:00"
		IMPOSSIBLE:
			return "НЕИЗВЕСТНО"
	return "--:--"

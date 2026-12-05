extends Node3D
## "Last Station" — the playable scene built on the 4-car metro model.
##
## The camera is a 45 degree side view: the train runs across the screen and the
## student is read in profile. The lens is what gives the shot its depth - a
## 35 mm on a 24 mm sensor at 5,65 m, close enough that the student reads 1,6
## times larger than in the old 9 m framing, so the near frames and the near
## bench sit visibly closer than the far wall while the composition stays a side
## view. A short smoothing lag and a small look-ahead lean keep the shot focused
## on the student without jitter. Near a wall the camera holds its safe axis
## instead of pushing into it; see the wall-stop block below.
##
## Looking into a closed car from the side puts the near wall and the near seat
## row straight in front of the student, so the near half of the shell becomes a
## translucent ghost at load time, and the roof, ceiling, windows, lamps and
## ceiling displays are removed on top of that. Collisions are untouched (they
## live on separate StaticBody3D nodes).
##
## The ride ends when the student steps onto the platform announced by the Algorithm.

const DAMAGE_CUES := {
	&"loud_passenger": "speaker_bass_hit",
	&"crying_child": "child_cry_loud",
	&"angry_passenger": "old_woman_angry_line",
	&"crowd_noise": "crowd_argument",
	&"random_noise": "random_clatter",
	&"station_doors": "station_door_hit",
	&"tunnel_shake": "rail_hit",
}
const RIDE_AUDIO_LOOPS := ["train_rolling", "train_rolling_distant", "quake_rumble",
	"electrical_hum", "critical_heartbeat", "crowd_murmur_loop"]

const SecretPassengers := preload("res://dialogue/secret_passengers.gd")
const OBSERVER_FRAMES := preload("res://assets/characters/witness/witness_frames.tres")
const PlatformPowerBanks := preload("res://survival/platform_power_banks.gd")
const AlgorithmScenarios := preload("res://dialogue/algorithm_scenarios.gd")
const PlayerStats := preload("res://survival/player_stats.gd")
const DamageSystem := preload("res://survival/damage_system.gd")
const SurvivalHUD := preload("res://survival/survival_hud.gd")
const GameOver := preload("res://survival/game_over.gd")
const PlatformSeats := preload("res://crowd/scripts/platform_seats.gd")
const PLATFORM_PASSENGERS := 60
const TrackTunnel := preload("res://scripts/track_tunnel.gd")

const ARRIVAL_DISTANCE := 140.0
const ARRIVAL_TIME := 9.0
const DEPART_DISTANCE := -ARRIVAL_DISTANCE
const DEPART_TIME := 6.0

const TRAIN_ENTRY := Vector3(0.0, 1.16, 34.0)
const PLATFORM_ENTRY := Vector3(-3.85, 1.14, 32.75)

const CAR_HALF_LENGTH := 38.27
const CAR_PITCH := 20.2
const TRAIN_HALF_LENGTH := 40.1
const TRAIN_HALF_WIDTH := 1.34
## Leave room for both actors to be seen past the carriage shell in the finale.
const DESTINATION_PLATFORM_CLEARANCE := 2.65

const CAMERA_PITCH_DEG := 45.0
## Movement yaw: the car runs along Z, so A/D must stay parallel to the aisle
## whatever angle the camera is swung to.
const CAMERA_YAW_DEG := 90.0
## No swing at all: dead square to the car, so the aisle and the seats keep their
## place on screen and only the lens supplies the depth.
const CAMERA_SWING_DEG := 0.0
## The lens is the dial for "how 3D does the car look". A 35 mm on a 24 mm sensor
## is the working lens: wide enough that the near window frames, near bench and
## platform read a head closer than the far wall, long enough that the car is not
## smeared across the frame. Wider (24 mm) inflates the ghost near half until the
## lower third is milky; longer (70 mm and up) flattens back into an elevation.
const CAMERA_FOCAL_MM := 35.0
const CAMERA_SENSOR_MM := 24.0

## Distance from the focus point back along the side view, in metres. The old
## shot stood 9,04 m back (6,2 m of carriage through the 35 mm lens); 5,65 m is
## 37,5 percent closer and draws the student 1,6 times larger, with the lens and
## the look direction untouched.
@export var camera_distance: float = 5.65
## How far the focus leans ahead of the student, in the walk direction, so the
## shot leaves room ahead. Eased, so it does not snap when the student stops.
@export var look_ahead: float = 0.5
## Seconds the camera takes to settle onto its target: gentle enough to hide the
## walk bob, short enough that the shot still feels locked to the student.
@export var follow_smoothing: float = 0.15
## The nearest a wall surface may come to the camera sphere, in metres. The
## camera centre is kept camera_radius + this far from the contact point.
@export var wall_stop_distance: float = 1.0
## Radius of the sphere swept from the current to the desired camera position.
## A thin ray slips past corners and past the hall wall's top edge; the sphere
## and its contact normal are what the stop is built on.
@export var camera_radius: float = 0.5

## The focus sits this high on the student, roughly the chest.
const CAMERA_FOCUS_HEIGHT := 0.95
## Raising the focus along the camera's own up axis drops the student a touch
## below the middle of the frame, which is what leaves room ahead.
const CAMERA_FRAME_RAISE := 0.25
## Stations and track move together in the carriage's reference frame so
## walking, sitting and the follow camera stay on the same carriage floor.
const RIDE_CRUISE_SPEED := 10.2
const RIDE_ACCEL_SHARE := 0.12
const RIDE_BRAKE_SHARE := 0.12
const MIN_TUNNEL_BAYS := 6
const LINK_MIN_TIME := 4.0
const DEBUG_RIDE_RATE := 4.0
const DOOR_PLAYER_GRACE := 2.0

## Hall length along the track, in route order. The maps carry the same value
## as platform_length; the authored level-0 hall matches the Raiymbek map.
const HALL_LENGTHS: Array[float] = [
	80.0, 104.0, 104.0, 104.1, 118.2, 104.0, 104.0, 104.0, 110.3, 76.0,
	108.0, 123.567,
]

## Ease into the closer framing when the follow camera first runs.
const CAMERA_INTRO_TIME := 0.4
const CAMERA_INTRO_FACTOR := 1.6

## The wall stop. Physics layer 20, named "CameraWalls" in project.godot, is
## carried only by the wall, pillar, car shell and exit portal bodies; the
## player, benches, props and the train interior never enter it. The limit is
## recomputed from the desired position every frame, so it is a position clamp,
## never a camera mode: free axes keep following and a clear axis is released
## the same frame.
const CAMERA_WALL_LAYER := 1 << 19
## Long moves (the intro, a catch-up after a teleport) are cut into steps this
## long, so a fast frame can never carry the sphere across a thin wall.
const CAMERA_WALL_STEP := 0.25
## Redirects allowed in one frame: the sphere can slide along a face and still
## round a corner instead of stopping dead against the first one.
const CAMERA_WALL_SLIDES := 4
## A camera found already inside the stop band eases out over about this long.
## A path that hits a wall is still stopped hard in the same frame.
const CAMERA_WALL_PUSH_TIME := 0.15

const CAR_WALL_SURFACES: Array[String] = [
	"Body_DarkBlue", "Interior_LightGrey", "Door_Interior", "Black_Trim",
]

const DOOR_CLIPS := {"left": "Doors_Left_Open", "right": "Doors_Right_Open"}
const DOOR_REACH := 2.8

## The station sign above the platform-side doors. One small viewport feeds
## every panel, so the text scrolls in sync across the whole train.
## Map scenes for the 12 route stations, in the same order as RouteData.
const STATION_MAP_SLUGS: Array[String] = [
	"raiymbek", "zhibek", "almaly", "abay", "baiqonyr", "auezov",
	"alatau", "sairan", "moskva", "saryarqa", "bauyrjan", "qalqaman",
]

const STATION_SIGN_TEXT := "СТАНЦИЯ РАЙЫМБЕК БАТЫРА"
const STATION_SIGN_GAP := "     "
const STATION_SIGN_PIXELS := Vector2i(384, 104)
const STATION_SIGN_FONT_SIZE := 62
const STATION_SIGN_SPEED := 64.0
const STATION_SIGN_REFRESH := 1.0 / 30.0
const HUD_REFRESH := 0.08
const STATION_SIGN_SIZE := Vector2(0.96, 0.26)

## Sitting: seats are read off the model at load, not placed by hand. Every
## upward face of the blue cushion surface is a cushion top; the two triangles of
## one cushion are merged into a single spot. The anchors live on the aisle side
## of the bench, so the student's feet stay in the walkway while the drawn body
## drops into the seat.
const CAR_FLOOR_Y := 1.10
## Seat cushions sit about 0.42 m over the car floor (cushion tops at Y ~1.51).
const SEAT_TOP_MIN := CAR_FLOOR_Y + 0.32
const SEAT_TOP_MAX := CAR_FLOOR_Y + 0.58
## Cushion front edge is 0.78 m from the car centre line; the sprite plane sits
## just clear of it, and standing up returns the student to the middle of the
## aisle so the capsule never spawns inside the bench.
const SEAT_SIT_OFFSET := 0.72
const SEAT_STAND_OFFSET := 0.30
## Two triangles of one cushion are ~0.15 m apart; neighbouring cushions ~0.33 m.
const SEAT_MERGE := 0.22
## The student has to be at the bench, not merely in the aisle. Moving the body
## 0.7 m sideways while the stand-to-sit clip plays read as gliding across the
## floor; pressed against the bench the capsule stops 0.36 m from the seat spot,
## so the slide onto it is a short lean and the feet never skate.
const SEAT_REACH := 0.58
## The authored Vibration clip bobs the car by 8.5 mm, which is under a pixel on
## screen; it is played on its own player and scaled up to a visible rumble.
const RUMBLE_CLIP := "Vibration"
const RUMBLE_GAIN := 4.0
## The node the Vibration clip bounces, relative to the AnimationPlayer root.
const TRAIN_ROOT_NODE := "MetroTrain_4Cars"

## Everything below this distance from the car centre line is "near side": it
## sits between the camera and the aisle, so it is drawn as a ghost (see
## _ghost_near_side).
const CUT_X := 0.42
const STATION_VISIBILITY := preload("res://station_tools/station_visibility.gd")
const STATION_CAMERA_CLEARANCE := 1.65
const STATION_HALL_FLOOR_Y := 1.10
const STATION_FADE_SHADER := preload("res://shaders/station_near_fade.gdshader")
const STATION_ALPHA_CUTAWAY_SHADER := preload("res://shaders/station_cutaway_alpha.gdshader")
## Ceiling lamps and hatches: semi-transparent, still recognisable as lamps.
## Both opacity groups are adjustable in game - [ ] for the near side and , . for
## the ceiling - so they can be dialled in by eye without touching the code.
## 0 hides the two ceiling stripes completely; , . raises them back if wanted.
const FIXTURE_ALPHA := 0.0

## Opacity of the near half, per surface. Big panels have to be almost clear:
## a 40 percent wall turned the whole shot into frosted glass (a sheet of pale
## haze over every pixel, plus a second bench stacked over the first one). The
## thin frames, poles and rails stay readable instead - they are what tells the
## eye "there is a wall here" without covering the student.
const GHOST_ALPHA := {
	"Body_DarkBlue": 0.06,
	"Interior_LightGrey": 0.05,
	"Door_Interior": 0.07,
	"Gangway_Rubber": 0.12,
	"Seat_Blue": 0.1,
	"Seat_Frame": 0.22,
	"Signal_Red": 0.3,
	# Window frames, wall brackets, grab rails and poles stay readable on the near
	# side, so the wall and its windows still read as a wall.
	"Black_Trim": 0.45,
	"Chrome": 0.45,
	"Steel_Dark": 0.35,
}
const GHOST_ALPHA_FALLBACK := 0.2
## The readout reports this surface as the overall near-side value.
const GHOST_READOUT_SURFACE := "Body_DarkBlue"

const HIDDEN_SURFACES: Array[String] = [
	"Roof_Grey",
	"Roof_Equipment",
	"Ceiling_White",
	"Window_Glass_Tinted",
]

## The model reuses the "Underframe" material for the boxes standing on the roof
## - those were the hatches hanging over the aisle. Inside a car body node that
## material is only ever those boxes (the real undercarriage is a separate node),
## so they are hidden together with the roof.
const BODY_HIDDEN_SURFACES: Array[String] = ["Underframe"]

## Surfaces that make up the shell around the aisle. Their near half is dropped.
const CUT_SURFACES: Array[String] = [
	"Body_DarkBlue",
	"Interior_LightGrey",
	"Door_Interior",
	"Seat_Frame",
	"Seat_Blue",
	"Steel_Dark",
	"Chrome",
	"Black_Trim",
	"Signal_Red",
	"Gangway_Rubber",
]

@onready var train: Node3D = $Train
@onready var ride: CrowdRideController = $CrowdRide
@onready var station: Node3D = $Station
@onready var opposite_train: Node3D = get_node_or_null("OppositeTrain")
@onready var station_crowd_layer: Node3D = get_node_or_null("StationNPCs")
## The passengers inside the carriage. They are re-parented to the train while
## it drives off without the player, so they ride out with it.
@onready var carriage_crowd: Node3D = get_node_or_null("CrowdNPCs")
@onready var student: StudentActor = $Student
@onready var camera: Camera3D = $Camera3D
@onready var progress_label: Label = $HUD/Progress
@onready var prompt_label: Label = $HUD/Prompt
@onready var hint_label: Label = $HUD/Hint
@onready var tune_label: Label = $HUD/Tune
@onready var banner_label: Label = $HUD/Banner

var _player: StudentActor
var _camera_side: float = 0.0
var _anim_player: AnimationPlayer
## The near-side doors and the rumble need players of their own: one player can
## only run one clip, and the authored door clips pin the opposite side.
var _near_doors: AnimationPlayer
var _rumble: AnimationPlayer
var _train_audio_moving := false
var _train_audio_loop := ""
var _critical_audio := false
## The car body at rest, so the rumble can always be parked back on its marks.
var _car_rest := Transform3D()
var _doors: Array[MeshInstance3D] = []
var _door_open := {"left": false, "right": false}
## One entry per bench cushion, keyed "sit", "stand" and "facing".
var _seats: Array[Dictionary] = []
## The station's ring benches use the same sit path but keep their own list, so
## the train's authored 160 cushion anchors stay untouched.
var _station_seats: Array[Dictionary] = []
var _stand_spot := Vector3.ZERO
## Countdown for the "that bench is a ghost" message when F is pressed at the
## near half of the car, where there is no seat to sit on.
var _destination_station: StationData
var _observer: AnimatedSprite3D
var secret_passengers := SecretPassengers.new()
@onready var platform_power_banks: PlatformPowerBanks = $PlatformPowerBanks
@onready var algorithm_scenarios: AlgorithmScenarios = $AlgorithmScenarios
@onready var player_stats: PlayerStats = $PlayerStats
@onready var damage_system: DamageSystem = $DamageSystem
@onready var survival_hud: SurvivalHUD = $HUD/SurvivalHUD
@onready var game_over: GameOver = $GameOver

var _won := false
var _occupied_seat: Dictionary = {}
var _ghost_materials: Array[StandardMaterial3D] = []
var _faded_materials: Array[StandardMaterial3D] = []
## Look-ahead direction, eased so the focus does not snap when the student
## stops or turns.
var _look_ahead_dir := Vector3.ZERO
## Seconds left of the intro zoom at scene start.
var _intro_left := CAMERA_INTRO_TIME
## Per-axis speed ease for the wall stop: 0 is normal follow, 1 is fully eased.
## It is rebuilt from the desired position every frame, not a frozen state.
var _wall_sphere: SphereShape3D
var _wall_cast_from := Vector3.ZERO
var _wall_cast_to := Vector3.ZERO
var _wall_hit_point := Vector3.ZERO
var _wall_hit_normal := Vector3.ZERO
var _wall_clamped := Vector3.ZERO
var _wall_hit := false
## Axes actually pointing into a wall this frame, for the F3 readout.
var _wall_active_axes: Array[String] = []
var _wall_debug := false
var _wall_debug_print := ""
var _wall_debug_node: MeshInstance3D
var _wall_debug_mesh: ImmediateMesh
var _station_sign_label: Label
var _station_sign_viewport: SubViewport
var _station_sign_refresh_left := 0.0
var _prepared_station: Node3D
var _prepared_station_level := -1
var _station_to_prepare := -1
var _station_prepare_left := 0.0
var _hud_refresh_left := 0.0
var _frame_stamp := 0
var _frames_counted := 0
var _slow_frames := 0
var _stable_windows := 0
var _base_render_scale := 1.0
@export var adaptive_resolution := true
var _station_sign_text := STATION_SIGN_TEXT
var _station_sign_x := 0.0
var _station_sign_cycle := 0.0
var _station_view_position := Vector3.INF
var _arrival_in_progress := false
var _departure_elapsed := -1.0
var _station_map_root: Node3D
var _route_level := 0
var _station_ready_level := -1
var _link_root: Node3D
var _link_level := -1
var _link_distance := 0.0
var _link_time := 0.0
var _link_elapsed := 0.0
var _ride_rate := 1.0
## Edge detector for the Algorithm's first greeting when the player boards.
var _scenario_attempted_this_leg := false
var _fast_forward := false
var _tunnel: TrackTunnel
var _train_away := false
var _departure_tween: Tween
var _platform_guard: StaticBody3D
var _platform_end_guards: Node3D
@onready var passage: MetroPassage = get_node("/root/Passage")
@onready var crowd_spawner: CrowdSpawner = get_node_or_null("CrowdSpawner")


func _enter_tree() -> void:
	# Play starts in the normal render view even if this viewport was used
	# for geometry or collision diagnostics before loading the level.
	get_viewport().debug_draw = Viewport.DEBUG_DRAW_DISABLED
	get_tree().debug_collisions_hint = false


func _ready() -> void:
	_base_render_scale = get_viewport().scaling_3d_scale
	_player = student
	var destination_id := Dialogue.db.destination_station_id()
	for candidate in ride.route.stations:
		if candidate.station_id == destination_id:
			_destination_station = candidate
			break
	_camera_side = signf(sin(deg_to_rad(_camera_yaw())))
	camera.rotation_degrees = Vector3(-CAMERA_PITCH_DEG, _camera_yaw(), 0.0)
	camera.projection = Camera3D.PROJECTION_PERSPECTIVE
	camera.fov = _camera_fov()
	_remove_train_roof(train)
	_remove_train_roof(get_node_or_null("Station/OppositeTrain") as Node3D)
	_remove_train_roof(get_node_or_null("OppositeTrain") as Node3D)
	_relieve_flush_surfaces()
	# Before the near half is split off: the cushion tops are read from the whole
	# seat mesh, and the near bench would otherwise lose half its seats.
	_collect_seats()
	if crowd_spawner != null:
		crowd_spawner.set_train_seats(_seats)
	_ghost_near_side()
	_strip_ceiling_lines()
	_make_walls_double_sided()
	# Strip the roof/ceiling boxes first: those helpers rebuild the meshes, and a
	# rebuilt mesh forgets the surface overrides that hide Roof_Grey and friends.
	_remove_roof_hatches()
	_remove_ceiling_boxes()
	_remove_display_panels()
	_apply_cutaway()
	_fade_ceiling_fixtures()
	_hide_invisible_helpers()
	_build_station_signs()
	_clear_train_roof()
	_prepare_station()
	STATION_VISIBILITY.apply_roofs(station, "raiymbek")
	_fade_station_near_camera(station, "raiymbek")
	_build_whistle()
	_setup_shadow_lights()
	_tunnel = TrackTunnel.new()
	_tunnel.name = "TrackTunnel"
	add_child(_tunnel)
	_set_platform_track()
	# The authored Raiymbek hall is the level-0 station: it is already in place,
	# so the first ride only has to link it to the next hall.
	_station_ready_level = 0
	_remove_exit_posts()
	_collect_station_seats()
	if crowd_spawner != null:
		crowd_spawner.set_station_seats(_station_seats)
	_setup_camera_walls()
	_open_track_tunnels(station)
	if opposite_train != null:
		opposite_train.reparent(station, true)
	_build_wall_debug()
	_anim_player = train.get_node_or_null("AnimationPlayer")
	var carriage := train.get_node_or_null(TRAIN_ROOT_NODE) as Node3D
	if carriage != null:
		_car_rest = carriage.transform
	_prepare_animations()
	_collect_doors()
	_mark_platform_doors()

	# The sprite faces wherever the camera looks, but walking stays parallel to
	# the aisle: the shot can be swung without twisting the controls.
	_player.attach_view(camera, deg_to_rad(CAMERA_YAW_DEG))
	if SaveGame.from_pavilion:
		_start_on_platform()
	else:
		algorithm_scenarios.configure(SaveGame.current_difficulty)
	camera.global_position = _desired_camera_position()
	_update_station_cutaway()
	_update_hud()
	_update_tune_label()
	# Placed last: the platform population is already there on frame one, so no
	# passenger pops into existence after the player has started looking around.
	if crowd_spawner != null:
		crowd_spawner.populate_station(_current_hall())
		if not ride.is_survival():
			crowd_spawner.prepare_platform_boarding(crowd_spawner.platform_door_limit)
		# Resuming with the doors already open: let the waiting platform crowd
		# start walking in immediately, exactly as after a fresh arrival.
		if SaveGame.from_pavilion and not _arrival_in_progress and _door_open["left"] \
				and (crowd_spawner.station_boarding_share <= 0.0 or ride.is_survival()):
			crowd_spawner.board_waiting_passengers()
	ride.phase_changed.connect(_on_ride_phase_changed)
	ride.departure_started.connect(_on_departure_started)
	ride.travel_started.connect(_begin_link)
	ride.travel_fast_forward_requested.connect(_fast_forward_ride)
	ride.train_departed.connect(_on_train_departed)
	ride.train_returned.connect(_on_train_returned)
	# Диалоговый и звуковой слой из ТЗ: облачка пассажиров, Алгоритм, диктор,
	# осколки, финал. Автолоад сам находит игрока и толпу через game.
	Dialogue.attach(self)
	secret_passengers.setup(crowd_spawner, train, _player)
	player_stats.headphones.worn = not _player.has_headphones_off()
	survival_hud.bind(player_stats, camera, $Atmosphere)
	survival_hud.purchase_requested.connect(_purchase_lot)
	player_stats.depleted.connect(_on_nerves_depleted)
	player_stats.damaged.connect(_on_player_damaged)
	player_stats.headphones_recharged.connect(func() -> void: GameAudio.play("charge"))
	player_stats.talisman_changed.connect(func(active: bool) -> void:
		if not active:
			GameAudio.play("talisman_expired"))
	player_stats.item_purchased.connect(_on_item_purchased)
	damage_system.event_started.connect(_on_damage_event)
	if crowd_spawner != null:
		crowd_spawner.wave_flicker_requested.connect(func() -> void: GameAudio.play("switch"))
		crowd_spawner.survival_wave_changed.connect(func(wave: int) -> void:
			if wave > 1:
				GameAudio.play("scenario_warning"))
	_update_critical_audio(player_stats.nerves)
	player_stats.nerves_changed.connect(_on_nerves_changed)
	player_stats.headphones.charge_changed.connect(_on_headphone_charge_changed)
	game_over.restart_requested.connect(_restart_run)
	platform_power_banks.mount(_current_hall(), _route_level)
	# Prepare the first destination while the gameplay scene is still loading.
	_prepare_station_instance((_route_level + 1) % STATION_MAP_SLUGS.size())
	# The metro runs whether or not the player boards. When the train is already
	# standing at the platform (no arrival to play), open its doors and start the
	# timetable now; otherwise the end of the opening arrival does it.
	if not _arrival_in_progress:
		_set_left_doors(true)
		_begin_ride_service()


func _begin_ride_service(already_stopped: float = 0.0) -> void:
	platform_power_banks.mount_train(train)
	ride.begin_service(already_stopped, _route_level, ARRIVAL_TIME)


func _start_on_platform() -> void:
	var resuming := SaveGame.resume_requested
	var data := SaveGame.read_latest() if resuming else {}
	SaveGame.resume_requested = false
	if resuming:
		_show_route_station(clampi(int(data.get("station_level", 0)), 0, STATION_MAP_SLUGS.size() - 1))
	var entry := _platform_entry()
	_player.spawn_point = entry
	var foot = data.get("position", entry)
	_player.position = foot if foot is Vector3 and foot.is_finite() and foot.y > 0.35 else entry
	player_stats.restore_checkpoint(data.get("survival", {}))
	algorithm_scenarios.configure(SaveGame.current_difficulty)
	algorithm_scenarios.restore_checkpoint(data.get("algorithm_scenarios", {}))
	platform_power_banks.restore_checkpoint(data.get("platform_power_banks", {}))
	_player.restore_appearance(data.get("headphones_off", false), data.get("facing", 4))
	if not resuming:
		_arrival_in_progress = true
		_keep_player_off_the_track(true)
		train.position.z = ARRIVAL_DISTANCE
		if passage.busy:
			passage.finished.connect(_play_arrival, CONNECT_ONE_SHOT)
		else:
			_play_arrival()
	elif data.get("doors_open", true) and _anim_player != null:
		var clip: String = DOOR_CLIPS["left"]
		_anim_player.play(clip)
		_anim_player.seek(_anim_player.get_animation(clip).length, true)
		_door_open["left"] = true
	if data.get("won", false) and _is_on_destination_platform():
		_win.call_deferred(true)


func _play_arrival() -> void:
	await _approach_platform()
	_keep_player_off_the_track(false)
	var pause := 0.6
	await get_tree().create_timer(pause).timeout
	_arrival_in_progress = false
	_set_left_doors(true)
	if crowd_spawner != null and (crowd_spawner.station_boarding_share <= 0.0 or ride.is_survival()):
		crowd_spawner.board_waiting_passengers()
	_begin_ride_service(pause)


func _approach_platform() -> void:
	_set_train_rumble(true)
	var tween := create_tween()
	tween.tween_property(train, "position:z", 0.0, ARRIVAL_TIME) \
		.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	await tween.finished
	_set_train_rumble(false)


# --- поезд без игрока ----------------------------------------------------

func _on_train_departed(_level: int) -> void:
	_train_away = true
	_keep_player_off_the_track(true)
	if carriage_crowd != null:
		carriage_crowd.process_mode = Node.PROCESS_MODE_DISABLED
		carriage_crowd.reparent(train, true)
	_set_train_rumble(true)
	_departure_tween = create_tween()
	_departure_tween.tween_property(train, "position:z", DEPART_DISTANCE, DEPART_TIME) \
		.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
	await _departure_tween.finished
	_set_train_rumble(false)
	train.hide()
	_set_hall_collision(train, false)
	if crowd_spawner != null:
		crowd_spawner.replenish_waiting_crowd()


func _on_train_returned(_level: int) -> void:
	# A debug request can arrive before the previous service has cleared the
	# platform. Let that train finish leaving before revealing the next one.
	if _departure_tween != null and _departure_tween.is_running():
		await _departure_tween.finished
	if crowd_spawner != null and not ride.is_survival():
		crowd_spawner.prepare_platform_boarding(crowd_spawner.platform_door_limit)
	train.position.z = ARRIVAL_DISTANCE
	train.show()
	_arrival_in_progress = true
	await _approach_platform()
	_set_hall_collision(train, true)
	_train_away = false
	if carriage_crowd != null:
		carriage_crowd.reparent(self, true)
		carriage_crowd.process_mode = Node.PROCESS_MODE_INHERIT
	_keep_player_off_the_track(false)
	_arrival_in_progress = false
	_set_left_doors(true)
	if crowd_spawner != null:
		crowd_spawner.station_boarding_enabled = true
	ride.finish_train_return()


## Keep the gap safe whenever the train is away or the ends of the train
## and the platform do not line up.
func _keep_player_off_the_track(on: bool) -> void:
	if on:
		_platform_guard = _add_platform_barrier(self, Vector2(-1.10, 0.0), _hall_length(_route_level))
	elif _platform_guard != null:
		remove_child(_platform_guard)
		_platform_guard.queue_free()
		_platform_guard = null


func _set_platform_track() -> void:
	var half_length := _hall_length(_route_level) * 0.5
	_tunnel.set_platform(half_length)
	if crowd_spawner != null:
		crowd_spawner.platform_door_limit = half_length - 0.8
	if _platform_end_guards != null:
		remove_child(_platform_end_guards)
		_platform_end_guards.queue_free()
		_platform_end_guards = null
	if absf(half_length - TRAIN_HALF_LENGTH) > 0.25:
		_platform_end_guards = Node3D.new()
		_platform_end_guards.name = "PlatformEndGuards"
		add_child(_platform_end_guards)
		var start := minf(half_length, TRAIN_HALF_LENGTH) - 0.8
		var length := maxf(half_length, TRAIN_HALF_LENGTH) - start
		for side in [-1.0, 1.0]:
			_add_platform_barrier(_platform_end_guards, Vector2(-1.50, side * (start + length * 0.5)), length)


func _add_platform_barrier(parent: Node3D, center: Vector2, length: float) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.collision_mask = 0
	body.position = Vector3(center.x, CAR_FLOOR_Y + 1.5, center.y)
	var collider := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(0.24, 3.0, length)
	collider.shape = box
	body.add_child(collider)
	parent.add_child(body)
	return body


func _platform_entry() -> Vector3:
	var hall := _current_hall() as StationMap
	if hall != null and hall.player_spawn != null:
		return hall.player_spawn.global_position
	return PLATFORM_ENTRY


func _on_departure_started() -> void:
	survival_hud.set_shop_available(false)
	_departure_elapsed = 0.0
	if crowd_spawner != null:
		crowd_spawner.station_boarding_enabled = false


func _update_departure(delta: float) -> void:
	_departure_elapsed += delta
	if _door_open["left"]:
		var passenger_crossing := crowd_spawner != null and crowd_spawner.has_passengers_in_doorway()
		if (_player_blocking_doors() or passenger_crossing) and _departure_elapsed < DOOR_PLAYER_GRACE:
			return
		if crowd_spawner != null:
			crowd_spawner.settle_doorways_for_departure()
		if _player_blocking_doors() and not _won:
			damage_system.station_hazard()
			if player_stats.defeated:
				return
		_set_left_doors(false)
	if _anim_player != null and _anim_player.is_playing():
		return
	if crowd_spawner != null:
		crowd_spawner.cancel_platform_boarding()
	var elapsed := _departure_elapsed
	_departure_elapsed = -1.0
	ride.finish_departure(elapsed)


func is_player_inside_train() -> bool:
	return _player != null and _is_inside_carriage(_player.global_position)


func is_player_settled_inside_train() -> bool:
	if _arrival_in_progress or _train_away or passage.busy or not is_player_inside_train():
		return false
	# The outer strip is still the doorway. Start counting once the student is
	# inside the aisle or the seating area.
	return train.to_local(_player.global_position).x > -TRAIN_HALF_WIDTH + 0.24


func _is_inside_carriage(position_in_world: Vector3) -> bool:
	var feet := train.to_local(position_in_world)
	return absf(feet.x) < TRAIN_HALF_WIDTH and absf(feet.z) < TRAIN_HALF_LENGTH \
		and feet.y > 0.8 and feet.y < 3.3


func _player_blocking_doors() -> bool:
	if _player == null or is_player_inside_train():
		return false
	var door := _nearest_door("left")
	if door == null:
		return false
	# Only the actual doorway gap blocks the leaves. Standing on the platform
	# nearby does not hold the train, otherwise the doors never close.
	var dx := absf(_player.global_position.x - door.global_position.x)
	var dz := absf(_player.global_position.z - door.global_position.z)
	return dx < 0.55 and dz < 1.3


func _set_left_doors(open: bool) -> void:
	if _anim_player == null or _door_open["left"] == open:
		return
	_door_open["left"] = open
	var clip: String = DOOR_CLIPS["left"]
	var reversing := _anim_player.is_playing() and _anim_player.current_animation == clip
	var progress := _anim_player.current_animation_position if reversing else 0.0
	_anim_player.play(clip, 0.0, 1.0 if open else -1.0, not open)
	if reversing:
		_anim_player.seek(progress, true)
	GameAudio.play("door_open" if open else "door_close", _nearest_door("left"))


func _on_ride_phase_changed(phase_name: String, level: int, is_real_station: bool) -> void:
	if phase_name != "СТОЯНКА":
		return
	damage_system.reset_phase()
	_show_route_station(level)
	_set_station_sign_name(ride.get_station_name())
	Dialogue.on_station_stop(ride.get_station_name(), level)
	_prefetch_station(ride.get_next_level())
	if is_real_station or ride.is_survival():
		_set_left_doors(true)


## Mounts a hall directly for a checkpoint or a scene inspection. Ordinary
## arrival promotes the already aligned incoming hall in _finish_link.
func _show_route_station(level: int) -> void:
	if _station_ready_level == level:
		return
	var next_map: Node3D
	if level != 0:
		next_map = _instantiate_station_map(level)
		if next_map == null:
			return
	_clear_station_map()
	_station_map_root = next_map
	_route_level = level
	station.position.z = 0.0
	station.visible = level == 0
	_set_hall_collision(station, level == 0)
	_set_platform_track()
	if crowd_spawner != null:
		crowd_spawner.station_boarding_enabled = true
		_rebuild_platform_crowd(level)
	_station_ready_level = level
	platform_power_banks.mount(_current_hall(), _route_level)


## Rebuilds the platform crowd of a mounted hall. The linked ride places its
## crowd ahead of time instead, with the same shift as the hall, so it rides in
## with the platform rather than appearing in the shot.
func _rebuild_platform_crowd(level: int) -> void:
	if crowd_spawner == null:
		return
	if level == 0:
		# The authored hall: people wait near the track edge, not spread across
		# the whole hall where the carriage windows cannot see them.
		crowd_spawner.rebuild_station_crowd(-8.3, -2.7, -30.0, 35.5, 1.10,
			PLATFORM_PASSENGERS, _station_seats, station)
		return
	if _station_map_root == null:
		return
	var width := float(_station_map_root.get("platform_width"))
	var length := float(_station_map_root.get("platform_length"))
	var edge := float(_station_map_root.get("platform_edge_x"))
	var floor_y := float(_station_map_root.get("floor_y"))
	if width <= 0.0 or length <= 0.0:
		return
	# Keep the platform crowd on the strip between the carriage and the
	# camera-side architecture: the old -8 m band let people walk through the
	# pylon rows and the hall walls of the kept maps.
	crowd_spawner.rebuild_station_crowd(
		edge - 2.1, edge - 0.8,
		-length * 0.5 + 8.0, length * 0.5 - 8.0,
		floor_y, PLATFORM_PASSENGERS, _platform_seats(_station_map_root), _station_map_root
	)


## Places the platform crowd for `level` with the same shift as the hall the
## train is riding into, so it rides in with the platform.
func _spawn_link_crowd(level: int) -> void:
	if crowd_spawner == null:
		return
	if level == 0:
		crowd_spawner.link_station_crowd(-_link_distance, -8.3, -2.25, -34.0, 36.0,
			CAR_FLOOR_Y, PLATFORM_PASSENGERS, _station_seats, station)
		return
	var width := float(_link_root.get("platform_width"))
	var length := float(_link_root.get("platform_length"))
	var edge := float(_link_root.get("platform_edge_x"))
	var floor_y := float(_link_root.get("floor_y"))
	if width <= 0.0 or length <= 0.0:
		return
	# Same narrow strip as the standing crowd: no walking through pylon rows.
	crowd_spawner.link_station_crowd(
		-_link_distance,
		edge - 2.1, edge - 0.8,
		-length * 0.5 + 8.0, length * 0.5 - 8.0,
		floor_y, PLATFORM_PASSENGERS, _platform_seats(_link_root), _link_root
	)


## Builds a station hall for `level` and adds it to the scene. The caller owns
## it, so the ride can mount the next hall while the current one is still up.
func _station_scene_path(level: int) -> String:
	var slug := STATION_MAP_SLUGS[level]
	return "res://station_maps/%s/%s.tscn" % [slug, slug]


func _prefetch_station(level: int) -> void:
	if level == 0 or level == _prepared_station_level or DisplayServer.get_name() == "headless":
		return
	var path := _station_scene_path(level)
	if ResourceLoader.exists(path) and not ResourceLoader.has_cached(path) \
			and ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_INVALID_RESOURCE:
		ResourceLoader.load_threaded_request(path, "PackedScene")


func _load_station_scene(level: int) -> PackedScene:
	var path := _station_scene_path(level)
	if not ResourceLoader.exists(path):
		push_warning("Station map not found: " + path)
		return null
	var status := ResourceLoader.load_threaded_get_status(path)
	if status == ResourceLoader.THREAD_LOAD_LOADED or status == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		return ResourceLoader.load_threaded_get(path) as PackedScene
	return load(path) as PackedScene


func _prepare_station_instance(level: int) -> void:
	if level <= 0 or level == _prepared_station_level:
		return
	if is_instance_valid(_prepared_station):
		_prepared_station.free()
	_prepared_station = null
	_prepared_station_level = -1
	var packed := _load_station_scene(level)
	if packed != null:
		_prepared_station = packed.instantiate() as Node3D
		if _prepared_station != null:
			_prepared_station_level = level


func _tick_station_preparation(delta: float) -> void:
	if _station_to_prepare < 0:
		return
	_station_prepare_left -= delta
	if _station_prepare_left > 0.0:
		return
	var path := _station_scene_path(_station_to_prepare)
	if ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		return
	_prepare_station_instance(_station_to_prepare)
	_station_to_prepare = -1


func _instantiate_station_map(level: int) -> Node3D:
	_prepare_station_instance(level)
	var map := _prepared_station if _prepared_station_level == level else null
	if map == null:
		return null
	_prepared_station = null
	_prepared_station_level = -1
	var slug := STATION_MAP_SLUGS[level]
	add_child(map)
	# Use the station map's own floor/columns/stairs collision. Only the
	# train-side edge guards are removed: they would block stepping between the
	# carriage and the platform. The far-side guards stay in place.
	for node in map.find_children("*", "StaticBody3D", true, false):
		var body := node as StaticBody3D
		var parent := body.get_parent() as Node3D
		if parent != null and String(parent.name).begins_with("PlatformEdgeGuard"):
			var guard_x := parent.global_position.x
			if parent is MeshInstance3D:
				var mesh := parent as MeshInstance3D
				guard_x = mesh.to_global(mesh.get_aabb().get_center()).x
			var platform := map as StationMap
			var far_edge := platform.platform_edge_x - platform.platform_width
			if guard_x > far_edge + 0.5:
				body.collision_layer = 0
				body.collision_mask = 0
			continue
		# The camera boom must treat the loaded hall's walls, columns, end walls
		# and stairs like the authored station's: without this it walks straight
		# into a station map's wall and the view goes black.
		body.collision_layer |= CAMERA_WALL_LAYER
	var map_env := map.get_node_or_null("WorldEnvironment")
	if map_env != null:
		map_env.environment = null
	# The standalone map's directional fill would illuminate the whole
	# route even while the hall was hundreds of metres away. Each pair of
	# consecutive maps uses distinct layers for its fill.
	var fill_layer := 1 << (1 + level % 2)
	for node in map.find_children("*", "DirectionalLight3D", true, false):
		(node as DirectionalLight3D).light_cull_mask = fill_layer
	for node in map.find_children("*", "GeometryInstance3D", true, false):
		(node as GeometryInstance3D).layers |= fill_layer
	for node in map.find_children("*", "Light3D", true, false):
		var map_light := node as Light3D
		if map_light.shadow_enabled:
			_map_shadow_lights.append(map_light)
	_fade_station_near_camera(map, slug)
	_open_track_tunnels(map)
	map.set_meta(&"passenger_seats", PlatformSeats.collect(map as StationMap))
	return map


func _platform_seats(hall: Node3D) -> Array[Dictionary]:
	if hall == station:
		return _station_seats
	return hall.get_meta(&"passenger_seats") if hall != null else [] as Array[Dictionary]


func _clear_station_map() -> void:
	var alive: Array[Light3D] = []
	for light in _map_shadow_lights:
		if not is_instance_valid(light):
			continue
		if _station_map_root != null and _station_map_root.is_ancestor_of(light):
			continue
		alive.append(light)
	_map_shadow_lights = alive
	if _station_map_root != null:
		remove_child(_station_map_root)
		_station_map_root.queue_free()
		_station_map_root = null


## Keep the artist's original collision layers when a hall is put back into
## service. Moving scenery must not shove the student or stop the camera.
func _set_hall_collision(hall: Node3D, enabled: bool) -> void:
	for node in hall.find_children("*", "CollisionObject3D", true, false):
		var body := node as CollisionObject3D
		if enabled and body.has_meta(&"parked_collision"):
			var layers: Vector2i = body.get_meta(&"parked_collision")
			body.collision_layer = layers.x
			body.collision_mask = layers.y
			body.remove_meta(&"parked_collision")
		elif not enabled and not body.has_meta(&"parked_collision"):
			body.set_meta(&"parked_collision", Vector2i(body.collision_layer, body.collision_mask))
			body.collision_layer = 0
			body.collision_mask = 0


## The station exports include closed tunnel extensions. Replace the ones
## intersecting this track with the open cross-section used along the route.
func _open_track_tunnels(hall: Node3D) -> void:
	for node in hall.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		var mesh_name := String(mesh.name).to_lower()
		if mesh.mesh == null or not mesh_name.contains("tunnel") 				or "stair" in mesh_name or "escalator" in mesh_name:
			continue
		var bounds: AABB = mesh.global_transform * mesh.get_aabb()
		if bounds.end.x < -3.2 or bounds.position.x > 3.2 or bounds.end.y < 0.6:
			continue
		mesh.hide()
		for child in mesh.find_children("*", "CollisionObject3D", true, false):
			var body := child as CollisionObject3D
			body.collision_layer = 0
			body.collision_mask = 0


func _begin_link(level: int, duration: float) -> void:
	if _link_level >= 0:
		return
	Dialogue.on_travel_start(level)
	if level == 0:
		station.show()
		station.position.z = 0.0
		station.force_update_transform()
		for node in station.find_children("*", "CollisionObject3D", true, false):
			(node as CollisionObject3D).force_update_transform()
		_set_hall_collision(station, true)
	else:
		_link_root = _instantiate_station_map(level)
		if _link_root == null:
			push_warning("Unable to open the next station; holding at the current platform.")
			if crowd_spawner != null:
				crowd_spawner.station_boarding_enabled = true
			ride.hold_at_platform()
			return
	_link_level = level
	var from_half := _hall_length(_route_level) * 0.5
	var to_half := _hall_length(level) * 0.5
	var hall_length := from_half + to_half
	var bays := maxi(MIN_TUNNEL_BAYS, roundi((_ride_distance(duration) - hall_length) / TrackTunnel.BAY))
	_link_distance = hall_length + bays * TrackTunnel.BAY
	_link_time = maxf(duration, LINK_MIN_TIME)
	_link_elapsed = 0.0
	_station_to_prepare = (level + 1) % STATION_MAP_SLUGS.size()
	_station_prepare_left = minf(_link_time * 0.35, 9.0)
	_prefetch_station(_station_to_prepare)
	player_stats.begin_leg()
	damage_system.reset_phase(_link_time)
	_ride_rate = 1.0
	_fast_forward = false
	if _platform_end_guards != null:
		_set_hall_collision(_platform_end_guards, false)
	_tunnel.set_route(from_half, to_half, _link_distance)
	_set_hall_collision(_current_hall(), false)
	# Sample the incoming platform on its walkable collider before parking it.
	_spawn_link_crowd(level)
	if crowd_spawner != null:
		# Boarding paths are planned in batches once the incoming hall is
		# stationary and its doors open.
		crowd_spawner.pause_linked_ambient()
	_set_hall_collision(_incoming_hall(), false)
	_set_hall_offset(0.0)
	_set_train_rumble(true)
	secret_passengers.begin_leg()
	_scenario_attempted_this_leg = false
	_try_start_algorithm_scenario()


func _try_start_algorithm_scenario() -> void:
	var remaining := _link_time - _link_elapsed
	if _scenario_attempted_this_leg or _won or remaining < 8.0 or not Dialogue.can_start_scenario():
		return
	_scenario_attempted_this_leg = true
	algorithm_scenarios.begin_leg(remaining)


func _fast_forward_ride() -> void:
	_fast_forward = true


func _update_link(delta: float) -> void:
	_try_start_algorithm_scenario()
	if _fast_forward:
		_ride_rate = move_toward(_ride_rate, DEBUG_RIDE_RATE, delta * 3.0)
	var elapsed := minf(delta * _ride_rate, _link_time - _link_elapsed)
	_link_elapsed += elapsed
	algorithm_scenarios.advance_leg(elapsed, is_player_inside_train())
	if player_stats.defeated:
		return
	_set_hall_offset(_link_distance * _ride_position(_link_elapsed / _link_time))
	if _link_elapsed >= _link_time:
		_finish_link()
		ride.finish_travel()


## How much of the leg is behind us at `u` (0 at the stop, 1 at the next one):
## a gentle pull-away, a long cruise at RIDE_CRUISE_SPEED and a brake that
## reaches a standstill on exactly the last frame. It is the integral of a
## trapezoid speed profile normalised to the whole leg.
func _ride_position(u: float) -> float:
	var lead := RIDE_ACCEL_SHARE
	var tail := RIDE_BRAKE_SHARE
	var cruise := 1.0 - lead - tail
	# Distance is one leg; with that profile the peak speed is one over this.
	var speed := 1.0 / (lead * 0.5 + cruise + tail * 0.5)
	if u <= 0.0:
		return 0.0
	if u >= 1.0:
		return 1.0
	if u < lead:
		return speed * u * u / (2.0 * lead)
	if u < lead + cruise:
		return speed * (lead * 0.5 + (u - lead))
	var left := 1.0 - u
	return 1.0 - speed * left * left / (2.0 * tail)


## Metres between two stops for a leg of `duration`: the cruise speed times the
## time actually spent cruising, so the acceleration at both ends is paid for
## out of the same leg.
func _ride_distance(duration: float) -> float:
	var cruise_share := 1.0 - (RIDE_ACCEL_SHARE + RIDE_BRAKE_SHARE) * 0.5
	return RIDE_CRUISE_SPEED * cruise_share * duration


func _current_hall() -> Node3D:
	return station if _route_level == 0 else _station_map_root


func _incoming_hall() -> Node3D:
	return station if _link_level == 0 else _link_root


func _set_hall_offset(offset: float) -> void:
	_current_hall().position.z = offset
	_incoming_hall().position.z = offset - _link_distance
	_tunnel.position.z = offset
	if station_crowd_layer != null:
		station_crowd_layer.position.z = offset


func _finish_link() -> void:
	if _link_level < 0:
		return
	algorithm_scenarios.finish_leg()
	player_stats.finish_leg()
	if _route_level == 0:
		station.hide()
	else:
		_clear_station_map()
	_route_level = _link_level
	_station_ready_level = _link_level
	_station_map_root = _link_root
	_link_root = null
	_link_level = -1
	platform_power_banks.mount(_current_hall(), _route_level)
	_set_hall_collision(_current_hall(), true)
	_set_platform_track()
	_set_train_rumble(false)
	if crowd_spawner != null:
		crowd_spawner.retire_linked_station_crowd()
		# Keep every arriving passenger on the same world position when the
		# common crowd layer is reset to the new platform's origin.
		crowd_spawner.settle_linked_station_crowd(_link_distance)
		crowd_spawner.station_boarding_enabled = true
	if station_crowd_layer != null:
		station_crowd_layer.position.z = 0.0
		station_crowd_layer.process_mode = Node.PROCESS_MODE_INHERIT


func _set_train_rumble(active: bool) -> void:
	if active != _train_audio_moving:
		_train_audio_moving = active
		if active:
			var distant := _train_away or _arrival_in_progress
			_train_audio_loop = "train_rolling_distant" if distant else "train_rolling"
			GameAudio.start_loop(_train_audio_loop, 0.45)
			GameAudio.play("train_start", train if distant else null)
		else:
			GameAudio.stop_loop(_train_audio_loop, 0.55)
			if not _train_away or _arrival_in_progress:
				GameAudio.play("train_brake", train if _arrival_in_progress else null)
	if _rumble == null:
		return
	if active:
		_rumble.play(RUMBLE_CLIP)
	else:
		_rumble.stop()
		var carriage := train.get_node_or_null(TRAIN_ROOT_NODE) as Node3D
		if carriage != null:
			carriage.transform = _car_rest


func _hall_length(level: int) -> float:
	var hall: Node3D
	if level == _route_level:
		hall = _current_hall()
	elif level == _link_level:
		hall = _incoming_hall()
	if hall is StationMap and hall.platform_length > 1.0:
		return hall.platform_length
	return HALL_LENGTHS[level]


func _resume_after_failed_load() -> void:
	_player.set_physics_process(true)
	$Atmosphere.fade_beds_in()


func _save_checkpoint() -> void:
	if not is_node_ready() or player_stats.defeated:
		return
	# A seated actor resumes in the clear space in front of the cushion.
	var foot := _player.global_position if _player.can_sit() else _stand_spot
	if foot.y < 0.35:
		foot = _player.spawn_point
	SaveGame.write_checkpoint({
		"position": foot, "station_level": _route_level, "won": _won,
		"doors_open": _door_open["left"] or _arrival_in_progress,
		"headphones_off": _player.has_headphones_off(), "facing": _player.facing_sector(),
		"survival": player_stats.checkpoint(),
		"algorithm_scenarios": algorithm_scenarios.checkpoint(),
		"platform_power_banks": platform_power_banks.checkpoint(),
	})


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST:
		_save_checkpoint()


func _exit_tree() -> void:
	if is_instance_valid(_prepared_station):
		_prepared_station.free()
	if is_node_ready():
		get_viewport().scaling_3d_scale = _base_render_scale
	Dialogue.detach()
	_stop_ride_audio()
	GameAudio.stop_one_shots()


func _process(delta: float) -> void:
	_update_render_scale()
	if _won:
		_process_camera(delta)
		return
	_tick_station_preparation(delta)
	if player_stats.defeated:
		return
	_update_whistle(delta)
	if player_stats.defeated:
		return
	_update_shadow_lights()
	if _link_level >= 0:
		_update_link(delta)
	elif _departure_elapsed >= 0.0:
		_update_departure(delta)
	if player_stats.defeated:
		return
	if crowd_spawner != null:
		var open: bool = _can_toggle_doors() and _door_open["left"] \
			and (_anim_player == null or not _anim_player.is_playing())
		crowd_spawner.set_passenger_doors_open(open)
	_process_camera(delta)
	_tick_station_sign(delta)

	survival_hud.set_shop_available(_auction_available())
	_hud_refresh_left -= delta
	if _hud_refresh_left <= 0.0:
		_hud_refresh_left = HUD_REFRESH
		_update_hud()

	if _player.global_position.y < 0.35:
		var on_train := _link_level >= 0 or (not _train_away and not _arrival_in_progress
			and _player.position.x > -1.4)
		_player.spawn_point = TRAIN_ENTRY if on_train else _platform_entry()
		_player.respawn()

	player_stats.headphones.worn = not _player.has_headphones_off()
	GameAudio.set_headphone_muffling(player_stats.headphones.worn and player_stats.headphones.charge > 0.0)
	if not _arrival_in_progress and not passage.busy and not Dialogue.blocks_gameplay():
		player_stats.update_headphones(delta)
		algorithm_scenarios.step(delta)
		if player_stats.defeated:
			return
		damage_system.step(delta, _player.global_position, crowd_spawner, _is_inside_carriage)
		if player_stats.defeated:
			return

	secret_passengers.step(delta, is_player_inside_train() and not _train_away and not _arrival_in_progress)
	if _player.is_on_floor() and _is_on_destination_platform():
		_win()


## Frame-time feedback only changes the 3D viewport. A sustained overload
## lowers resolution; a long healthy interval is needed to restore it.
func _update_render_scale() -> void:
	if not adaptive_resolution or DisplayServer.get_name() == "headless":
		return
	var now := Time.get_ticks_usec()
	var elapsed := now - _frame_stamp
	_frame_stamp = now
	if not DisplayServer.window_is_focused() or elapsed > 100000:
		return
	_frames_counted += 1
	if elapsed > 18200:
		_slow_frames += 1
	if _frames_counted < 45:
		return
	var viewport := get_viewport()
	var current := viewport.scaling_3d_scale
	var minimum := minf(_base_render_scale, 0.70)
	if _slow_frames >= 18:
		_stable_windows = 0
		viewport.scaling_3d_scale = maxf(minimum, current - 0.1)
	elif _slow_frames <= 2:
		_stable_windows += 1
		if _stable_windows >= 8:
			_stable_windows = 0
			viewport.scaling_3d_scale = minf(_base_render_scale, current + 0.1)
	else:
		_stable_windows = 0
	_frames_counted = 0
	_slow_frames = 0


## Smooth follow and intro zoom, followed by the existing camera wall stop.
func _process_camera(delta: float) -> void:
	if _intro_left > 0.0:
		_intro_left = maxf(0.0, _intro_left - delta)

	_update_camera_focus(delta)
	var weight := 1.0 - exp(-delta / maxf(follow_smoothing, 0.001))
	var from := camera.global_position
	var target := from.lerp(_desired_camera_position(), weight)
	camera.global_position = _wall_limited_position(from, target, delta)
	_update_station_cutaway()
	if _wall_debug:
		_draw_wall_debug()


func _update_station_cutaway() -> void:
	var player_position := _player.global_position
	if player_position != _station_view_position:
		_station_view_position = player_position
		RenderingServer.global_shader_parameter_set(&"station_view_position", player_position)


func _unhandled_input(event: InputEvent) -> void:
	if passage.busy or player_stats.defeated:
		return
	if Dialogue.blocks_gameplay():
		return
	if Dialogue.is_busy() and (event.is_action_pressed(&"ui_cancel") or event.is_action_pressed(&"restart")):
		return
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_M:
		if _auction_available():
			survival_hud.toggle_shop()
			get_viewport().set_input_as_handled()
		return
	if event.is_action_pressed(&"ui_cancel") and survival_hud.shop_open:
		survival_hud.close_shop()
		get_viewport().set_input_as_handled()
		return
	if event.is_action_pressed(&"ui_cancel"):
		get_viewport().set_input_as_handled()
		_save_checkpoint()
		_player.set_physics_process(false)
		$Atmosphere.fade_beds_out()
		passage.failed.connect(_resume_after_failed_load, CONNECT_ONE_SHOT)
		passage.travel("res://scenes/main.tscn")
	elif event.is_action_pressed(&"restart"):
		_restart_run()
	elif event.is_action_pressed(&"interact") and not _won and not _arrival_in_progress:
		var aboard := is_player_inside_train()
		if (aboard or _link_level < 0) \
				and platform_power_banks.collect(_player.global_position, player_stats, aboard):
			get_viewport().set_input_as_handled()
		else:
			_toggle_doors()
	elif event.is_action_pressed(&"sit") and not _won:
		_toggle_sit()
	elif event.is_action_pressed(&"emote") and not _won:
		var headphones_off := _player.has_headphones_off()
		_player.toggle_headphones()
		if headphones_off != _player.has_headphones_off():
			GameAudio.play("switch")
	elif event is InputEventKey and event.pressed and not event.echo:
		match (event as InputEventKey).keycode:
			KEY_BRACKETLEFT:
				_step_opacity(_ghost_materials, -0.1)
			KEY_BRACKETRIGHT:
				_step_opacity(_ghost_materials, 0.1)
			KEY_COMMA:
				_step_opacity(_faded_materials, -0.1)
			KEY_PERIOD:
				_step_opacity(_faded_materials, 0.1)
			KEY_F3:
				_toggle_wall_debug()


func take_damage(amount: float) -> void:
	if not _won:
		player_stats.take_damage(amount)


func restore_nerves(amount: float) -> void:
	player_stats.restore_nerves(amount)


func _auction_available() -> bool:
	return not _won and not player_stats.defeated and not _arrival_in_progress \
		and not player_stats.on_leg and not _train_away and _departure_elapsed < 0.0 \
		and not passage.busy and not Dialogue.is_busy()


func _purchase_lot(item: StringName) -> void:
	if _auction_available() and not player_stats.buy(item):
		GameAudio.play("door_blocked")


func _on_item_purchased(item: StringName) -> void:
	if item == &"chocolate":
		GameAudio.play("wrapper")
		Dialogue.notify_chocolate()
	elif item == &"talisman":
		GameAudio.play("talisman")


func _on_nerves_changed(value: float) -> void:
	_update_critical_audio(value)
	if value > 0.0 and value < 40.0:
		Dialogue.notify_low_nerves()


func _on_headphone_charge_changed(value: float) -> void:
	if value <= 0.0:
		GameAudio.play("empty_charge")
		Dialogue.notify_headphones_empty()


func _update_critical_audio(value: float) -> void:
	var critical := value > 0.0 and value <= 30.0 and not _won
	if critical == _critical_audio:
		return
	_critical_audio = critical
	if critical:
		GameAudio.start_loop("critical_heartbeat", 0.28)
	else:
		GameAudio.stop_loop("critical_heartbeat", 0.38)


func _on_player_damaged(amount: float) -> void:
	if amount >= 1.8 and not player_stats.defeated:
		GameAudio.play("damage")


func _on_damage_event(id: StringName, source: Node3D) -> void:
	if DAMAGE_CUES.has(id):
		GameAudio.play(DAMAGE_CUES[id], source)


func _stop_ride_audio() -> void:
	GameAudio.clear_headphone_muffling()
	for id in RIDE_AUDIO_LOOPS:
		GameAudio.stop_loop(id)


func _on_nerves_depleted() -> void:
	secret_passengers.clear()
	algorithm_scenarios.stop()
	_stop_ride_audio()
	GameAudio.stop_one_shots()
	GameAudio.play("collapse")
	_player.velocity = Vector3.ZERO
	_player.set_physics_process(false)
	prompt_label.hide()
	survival_hud.set_shop_available(false)
	get_tree().paused = true
	game_over.show_defeat(survival_hud, algorithm_scenarios.defeat_comment)


func _restart_run() -> void:
	SaveGame.write_new_game(SaveGame.current_difficulty)
	get_tree().paused = false
	get_tree().reload_current_scene()


## Live dial for the two translucent groups. Called only from the [ ] , . keys.
func _step_opacity(materials: Array[StandardMaterial3D], step: float) -> void:
	tune_label.show()
	for material in materials:
		var color := material.albedo_color
		color.a = clampf(color.a + step, 0.0, 0.9)
		material.albedo_color = color
	_update_tune_label()


func _update_tune_label() -> void:
	var near := 0.0
	for material in _ghost_materials:
		if String(material.resource_name) == "%s_Near" % GHOST_READOUT_SURFACE:
			near = material.albedo_color.a
	var ceiling := 0.0
	if not _faded_materials.is_empty():
		ceiling = _faded_materials[0].albedo_color.a
	tune_label.text = "near side %d%%   ceiling %d%%      [  ]   ,  ." % [roundi(near * 100.0), roundi(ceiling * 100.0)]


## Yaw the camera actually stands at: the straight side view.
func _camera_yaw() -> float:
	return CAMERA_YAW_DEG + CAMERA_SWING_DEG


## Vertical field of view for CAMERA_FOCAL_MM, the way a lens is quoted: a
## 35 mm on a 24 mm sensor sees 37,8 degrees top to bottom.
func _camera_fov() -> float:
	return rad_to_deg(2.0 * atan(CAMERA_SENSOR_MM * 0.5 / CAMERA_FOCAL_MM))


## The look-ahead lean follows the walk, and eases back to centre when the
## student stands still: it is a focus offset, never a move of the student.
func _update_camera_focus(delta: float) -> void:
	var horizontal := Vector3(_player.velocity.x, 0.0, _player.velocity.z)
	var aim := Vector3.ZERO
	if horizontal.length() > 0.2:
		aim = horizontal.normalized()
	var rate := 6.0 if aim != Vector3.ZERO else 3.0
	_look_ahead_dir = _look_ahead_dir.lerp(aim, 1.0 - exp(-rate * delta))


func _camera_focus() -> Vector3:
	var focus := _player.global_position + Vector3(0.0, CAMERA_FOCUS_HEIGHT, 0.0)
	focus += _look_ahead_dir * look_ahead
	focus += camera.global_basis.y.normalized() * CAMERA_FRAME_RAISE
	return focus


## Ease in-out for the intro zoom, 0 at the far framing and 1 at the close one.
func _intro_eased() -> float:
	if _intro_left <= 0.0:
		return 1.0
	var t := clampf(1.0 - _intro_left / CAMERA_INTRO_TIME, 0.0, 1.0)
	return t * t * (3.0 - 2.0 * t)


## The intro zoom starts at the old distance and smoothsteps to the closer one.
func _current_camera_distance() -> float:
	return camera_distance * lerpf(CAMERA_INTRO_FACTOR, 1.0, _intro_eased())


func _desired_camera_position() -> Vector3:
	var focus := _camera_focus()
	var pitch := deg_to_rad(CAMERA_PITCH_DEG)
	var yaw := deg_to_rad(_camera_yaw())
	# How far back the camera has to stand, then back off along the side view:
	# the yaw keeps it square to the car, the pitch lifts it up the 45 degree
	# slope. Only the distance changed; the look direction did not.
	var distance := _current_camera_distance()
	var back := Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch))
	return focus + back * distance


# --- camera wall stop ----------------------------------------------------

## Physics layer setup, done once in the camera code so the authored model and
## station keep their collision untouched for the player. Only the shell,
## pillars, exit portals, exits and end walls are marked; floors, roofs, seats,
## benches, props and the player stay off the CameraWalls layer.
func _setup_camera_walls() -> void:
	for node in train.find_children("*", "StaticBody3D", true, false):
		var body := node as StaticBody3D
		var parent_name := String(body.get_parent().name)
		if parent_name.ends_with("_Walls") or parent_name == "Doors_Left" \
				or parent_name == "Doors_Right":
			body.collision_layer |= CAMERA_WALL_LAYER
	if station == null:
		return
	for wall in ["SideWalls", "EndWalls", "Pillars", "Tunnels", "Exits"]:
		var body := station.get_node_or_null("Collision/%s/StaticBody3D" % wall) as StaticBody3D
		if body != null:
			body.collision_layer |= CAMERA_WALL_LAYER
	_add_pillar_wall_proxies()


## The ring pillars are drawn by the bench prefab, but only their plinth and
## seat boxes are authored for the player. Give each column an invisible box on
## the CameraWalls layer, so the camera sphere cannot cut through the pillar
## itself; the boxes live on layer 20 only and never touch the player's collision
## or the benches.
func _add_pillar_wall_proxies() -> void:
	if station == null:
		return
	for node in station.get_children():
		if not String(node.name).begins_with("PillarBench_"):
			continue
		var anchor := node as Node3D
		if anchor == null:
			continue
		var body := StaticBody3D.new()
		body.name = "CameraWall_%s" % anchor.name
		body.collision_layer = CAMERA_WALL_LAYER
		body.collision_mask = 0
		var shape_node := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3(0.70, 2.50, 0.70)
		shape_node.shape = box
		body.add_child(shape_node)
		station.add_child(body)
		body.global_position = Vector3(anchor.global_position.x, 2.35,
				anchor.global_position.z)
		body.set_meta("camera_wall_proxy", true)


## One sphere sweep on the CameraWalls layer. Returns {} when the path is clear;
## otherwise the wall point, the outward normal and the safe fraction. The
## contact normal is read at the first-contact transform, so an edge or a corner
## gives the real push-out direction rather than the ray's travel direction.
func _cast_camera_sphere(from: Vector3, motion: Vector3) -> Dictionary:
	if _player == null or motion.length_squared() < 1e-10:
		return {}
	if _wall_sphere == null:
		_wall_sphere = SphereShape3D.new()
	_wall_sphere.radius = maxf(camera_radius, 0.01)
	var space := get_world_3d().direct_space_state
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = _wall_sphere
	query.transform = Transform3D(Basis.IDENTITY, from)
	query.motion = motion
	query.collision_mask = CAMERA_WALL_LAYER
	query.collide_with_bodies = true
	query.collide_with_areas = false
	query.exclude = [_player.get_rid()]
	var fractions := space.cast_motion(query)
	if fractions.size() < 2 or fractions[0] >= 1.0:
		return {}
	var normal := -motion.normalized()
	var point := from + motion * fractions[1] - normal * camera_radius
	# get_rest_info only reports while the shape overlaps, so ask at the
	# first-contact transform rather than at the safe one.
	var contact := PhysicsShapeQueryParameters3D.new()
	contact.shape = _wall_sphere
	contact.transform = Transform3D(Basis.IDENTITY, from + motion * fractions[1])
	contact.collision_mask = CAMERA_WALL_LAYER
	contact.collide_with_bodies = true
	contact.collide_with_areas = false
	contact.exclude = [_player.get_rid()]
	var rest := space.get_rest_info(contact)
	if not rest.is_empty():
		var contact_point: Vector3 = rest["point"]
		var contact_normal: Vector3 = rest["normal"]
		point = contact_point
		normal = contact_normal
	if normal.dot(from - point) < 0.0:
		normal = -normal
	return {"point": point, "normal": normal, "safe": fractions[0]}


## Hard positional limit, recomputed every frame and applied after the follow
## smoothing, look-ahead and intro. The sphere is swept in 0.25 m steps; a hit
## puts the centre camera_radius + wall_stop_distance from the contact point,
## and the remaining motion is projected onto the wall plane so the boom slides
## instead of sticking. Nothing is remembered between frames: a clear path just
## follows again.
func _wall_limited_position(from: Vector3, target: Vector3, delta: float) -> Vector3:
	_wall_active_axes.clear()
	_wall_hit = false
	_wall_cast_from = from
	_wall_cast_to = target
	_wall_hit_point = Vector3.ZERO
	_wall_hit_normal = Vector3.ZERO
	if _player == null:
		_wall_clamped = target
		return target
	var clearance := camera_radius + wall_stop_distance
	var result := from
	var remaining := target - from
	var steps := 0
	var slides := 0
	while remaining.length_squared() > 1e-10 and steps < 128:
		steps += 1
		var step_length := minf(remaining.length(), CAMERA_WALL_STEP)
		var step := remaining.normalized() * step_length
		var hit := _cast_camera_sphere(result, step)
		if hit.is_empty():
			result += step
			remaining -= step
			continue
		slides += 1
		if slides > CAMERA_WALL_SLIDES:
			break
		var normal: Vector3 = hit["normal"]
		var point: Vector3 = hit["point"]
		result = point + normal * clearance
		_wall_hit = true
		_wall_hit_point = point
		_wall_hit_normal = normal
		_record_wall_side(normal)
		# Slide: remove only the part of the motion that points into the wall;
		# the tangential part is re-cast on the next pass.
		remaining = target - result
		var into := remaining.dot(normal)
		if into < 0.0:
			remaining -= normal * into
	result = _push_out_of_walls(result, delta, clearance)
	_wall_clamped = result
	return result


## The camera's sphere must keep the full clearance from every CameraWalls
## face, not only the faces on this frame's path. A stationary sphere query
## finds the side walls the forward sweep never touches (the boom rides above
## the hall wall's top edge); the correction is eased so a teleported camera is
## pushed out over about CAMERA_WALL_PUSH_TIME instead of snapping.
func _push_out_of_walls(position: Vector3, delta: float, clearance: float) -> Vector3:
	if _player == null:
		return position
	var space := get_world_3d().direct_space_state
	var band := SphereShape3D.new()
	band.radius = clearance
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = band
	query.collision_mask = CAMERA_WALL_LAYER
	query.collide_with_bodies = true
	query.collide_with_areas = false
	# A corner can put two faces inside the band; collect both and push along
	# their combined normal. Excluding each body found lets the next query see
	# the other face instead of returning the same one again.
	var excluded: Array[RID] = [_player.get_rid()]
	var push_sum := Vector3.ZERO
	var max_push := 0.0
	for i in 3:
		query.transform = Transform3D(Basis.IDENTITY, position)
		query.exclude = excluded
		if space.intersect_shape(query, 1).is_empty():
			break
		var rest := space.get_rest_info(query)
		if rest.is_empty():
			break
		var rid: RID = rest["rid"]
		excluded.append(rid)
		var point: Vector3 = rest["point"]
		var normal: Vector3 = rest["normal"]
		if normal.dot(position - point) < 0.0:
			normal = -normal
		var push := maxf(0.0, clearance - position.distance_to(point))
		if push <= 0.0001:
			continue
		push_sum += normal * push
		max_push = maxf(max_push, push)
		_record_wall_side(normal)
	if max_push <= 0.0001 or push_sum.length_squared() < 1e-10:
		return position
	var direction := push_sum.normalized()
	# A shallow deficit is the follow's own per-frame creep and is corrected in
	# the same frame. A deep overlap (a teleport, a respawn) eases out at up to
	# one full band per CAMERA_WALL_PUSH_TIME, about 0.15 s.
	var max_step := clearance * delta / maxf(CAMERA_WALL_PUSH_TIME, 0.001)
	var amount := minf(max_push, max_step) if max_push > camera_radius else max_push
	return position + direction * amount


func _record_wall_side(normal: Vector3) -> void:
	var side := "left" if normal.x > 0.0 else "right"
	if absf(normal.z) > absf(normal.x):
		side = "front" if normal.z > 0.0 else "back"
	if not _wall_active_axes.has(side):
		_wall_active_axes.append(side)


func _build_wall_debug() -> void:
	_wall_debug_mesh = ImmediateMesh.new()
	_wall_debug_node = MeshInstance3D.new()
	_wall_debug_node.name = "CameraWallDebug"
	_wall_debug_node.mesh = _wall_debug_mesh
	_wall_debug_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.vertex_color_use_as_albedo = true
	material.no_depth_test = true
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_wall_debug_node.material_override = material
	_wall_debug_node.visible = false
	add_child(_wall_debug_node)


## F3: the sphere sweep, the contact point, the hard clamp and the clamped
## position, plus a line on stdout whenever the touched sides change. Off by
## default and cosmetic only.
func _toggle_wall_debug() -> void:
	_wall_debug = not _wall_debug
	_wall_debug_print = ""
	if _wall_debug_node != null:
		_wall_debug_node.visible = false
		_wall_debug_mesh.clear_surfaces()
	print("camera wall debug: ", "on" if _wall_debug else "off")


func _draw_wall_debug() -> void:
	if _wall_debug_node == null:
		return
	_wall_debug_node.visible = true
	_wall_debug_mesh.clear_surfaces()
	_wall_debug_mesh.surface_begin(Mesh.PRIMITIVE_LINES)
	# The sweep from the current to the desired position.
	_add_debug_line(_wall_cast_from, _wall_cast_to, Color(0.25, 1.0, 0.7))
	# The camera sphere and the stop band at the position actually written.
	_add_debug_circle(_wall_clamped, Vector3.RIGHT, Vector3.UP, camera_radius,
			Color(0.9, 0.9, 0.9))
	_add_debug_circle(_wall_clamped, Vector3.RIGHT, Vector3.BACK, camera_radius,
			Color(0.9, 0.9, 0.9))
	_add_debug_circle(_wall_clamped, Vector3.UP, Vector3.BACK, camera_radius,
			Color(0.9, 0.9, 0.9))
	_add_debug_circle(_wall_clamped, Vector3.RIGHT, Vector3.BACK,
			camera_radius + wall_stop_distance, Color(1.0, 0.82, 0.3))
	if _wall_hit:
		var clamp_point := _wall_hit_point \
				+ _wall_hit_normal * (camera_radius + wall_stop_distance)
		_add_debug_cross(_wall_hit_point, 0.18, Color(1.0, 0.25, 0.2))
		_add_debug_line(_wall_hit_point, clamp_point, Color(1.0, 1.0, 0.3))
		_add_debug_cross(clamp_point, 0.10, Color(0.4, 1.0, 0.4))
		_add_debug_cross(_wall_clamped, 0.12, Color(0.35, 0.6, 1.0))
	_wall_debug_mesh.surface_end()

	var state := "camera wall: %s" % ("/".join(_wall_active_axes)
			if not _wall_active_axes.is_empty() else "none")
	if state != _wall_debug_print:
		_wall_debug_print = state
		print(state)


func _add_debug_line(a: Vector3, b: Vector3, color: Color) -> void:
	_wall_debug_mesh.surface_set_color(color)
	_wall_debug_mesh.surface_add_vertex(a)
	_wall_debug_mesh.surface_set_color(color)
	_wall_debug_mesh.surface_add_vertex(b)


func _add_debug_cross(center: Vector3, size: float, color: Color) -> void:
	_add_debug_line(center - Vector3.RIGHT * size, center + Vector3.RIGHT * size, color)
	_add_debug_line(center - Vector3.UP * size, center + Vector3.UP * size, color)
	_add_debug_line(center - Vector3.BACK * size, center + Vector3.BACK * size, color)


func _add_debug_circle(center: Vector3, axis_a: Vector3, axis_b: Vector3,
		radius: float, color: Color) -> void:
	var segments := 24
	for i in segments:
		var a := TAU * float(i) / float(segments)
		var b := TAU * float(i + 1) / float(segments)
		_add_debug_line(
				center + (axis_a * cos(a) + axis_b * sin(a)) * radius,
				center + (axis_a * cos(b) + axis_b * sin(b)) * radius, color)


func destination_station_name() -> String:
	return _destination_station.display_name if _destination_station != null else ""


func is_destination_station(level: int) -> bool:
	return _destination_station != null and ride.route.get_station(level) == _destination_station


func _is_on_destination_platform() -> bool:
	if SaveGame.tutorial_active or _arrival_in_progress or _link_level >= 0 \
			or not is_destination_station(_route_level):
		return false
	var hall := _current_hall()
	var map := hall as StationMap
	var feet := _player.global_position
	var floor_y := CAR_FLOOR_Y
	var edge := -1.45
	var width := 8.4
	if map != null:
		feet = map.to_local(feet)
		floor_y = map.floor_y
		edge = map.platform_edge_x
		width = map.platform_width
	return feet.x <= edge - minf(DESTINATION_PLATFORM_CLEARANCE, width * 0.5) and feet.x >= edge - width \
		and absf(feet.z) < _hall_length(_route_level) * 0.5 \
		and absf(feet.y - floor_y) < 0.30


func _win(resuming_completed := false) -> void:
	if _won or player_stats.defeated or not _is_on_destination_platform():
		return
	_won = true
	secret_passengers.clear()
	algorithm_scenarios.stop()
	ride.process_mode = Node.PROCESS_MODE_DISABLED
	_set_train_rumble(false)
	GameAudio.stop_loop("critical_heartbeat", 0.35)
	progress_label.hide()
	prompt_label.hide()
	hint_label.hide()
	$CrowdHUD.hide()
	survival_hud.hide()
	_player.play_victory()
	GameAudio.play("victory")
	if resuming_completed and bool(SaveGame.story_get("observer_ending_seen", false)):
		show_ride_complete()
	elif not Dialogue.on_goal_reached():
		show_ride_complete()


func show_observer() -> void:
	if is_instance_valid(_observer):
		return
	_observer = AnimatedSprite3D.new()
	_observer.name = "Observer"
	_observer.sprite_frames = OBSERVER_FRAMES
	_observer.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	_observer.pixel_size = 0.028
	_observer.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
	_observer.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_observer.rotation.y = PI * 0.5
	var hall := _current_hall()
	var feet := _player.global_position
	var platform := hall as StationMap
	var floor_y := platform.floor_y + platform.global_position.y if platform != null else CAR_FLOOR_Y
	hall.add_child(_observer)
	_observer.global_position = _observer_platform_position(feet, floor_y, hall.global_position.z)
	_observer.animation_finished.connect(set_observer_speaking.bind(false))
	_observer.play(&"idle_front")


func _observer_platform_position(feet: Vector3, floor_y: float, hall_center_z: float) -> Vector3:
	var center := Vector3(feet.x - 0.18, floor_y + 0.86, feet.z)
	var toward_center := -1.0 if feet.z > hall_center_z else 1.0
	var space := get_world_3d().direct_space_state
	var sight := PhysicsRayQueryParameters3D.new()
	sight.from = _desired_camera_position()
	sight.collision_mask = _player.collision_mask
	sight.exclude = [_player.get_rid()]
	for offset in [1.75, -1.75, 1.2, -1.2]:
		var candidate := center + Vector3(0.0, 0.0, offset * toward_center)
		sight.to = candidate
		if not space.intersect_ray(sight).is_empty():
			continue
		sight.to = candidate + Vector3.UP * 0.55
		if space.intersect_ray(sight).is_empty():
			return candidate
	return center + Vector3(0.0, 0.0, toward_center * 1.75)


func set_observer_speaking(speaking: bool) -> void:
	if is_instance_valid(_observer):
		if speaking:
			_observer.stop()
			_observer.play(&"talk_front")
		else:
			_observer.play(&"idle_front")


func show_ride_complete() -> void:
	banner_label.text = "Поездка завершена\n\nR  —  начать заново"
	banner_label.show()


# --- cutaway -------------------------------------------------------------

## Overhead parts hide the student from the side too: roof, ceiling, window
## glass and the gangway roofs are swapped for a transparent override, so the
## model, the meshes and every collision stay exactly as authored.
## The model lays its detail work exactly flush with the panel behind it: window
## frames, door trim, the steel panels on the inner skin and the bellows all sit
## in the same plane as the shell. Two coincident faces with the same facing fight
## over the depth buffer, and the pattern dances across the surface whenever the
## camera slides - the rumble made it obvious. Each detail surface is pushed out
## along its own normals by a bit over a millimetre: 0.2 of a pixel at this
## camera scale, and far more than the depth buffer needs to keep one winner.
## The floor covering comes first on purpose: the sprite's feet are pinned just
## below the floor line, so the aisle is the one surface that may only move by a
## fraction of a millimetre.
const FLUSH_SURFACES: Array[String] = [
	"Floor_Lino", "Black_Trim", "Steel_Dark", "Chrome", "Gangway_Rubber",
]
## Each material of the list steps a little further out, and every node adds a
## spread of its own, so parts that all sit on the floor line stop sharing it.
const SURFACE_RELIEF := 0.001


func _relieve_flush_surfaces() -> void:
	var meshes := _find_meshes(train)
	for rank in meshes.size():
		var mesh_node := meshes[rank]
		# The grab rails are the fixed reference the trim is measured against:
		# moving both of them would leave the two chromes in the same plane again.
		if String(mesh_node.name).ends_with("_Handrails"):
			continue
		var mesh: Mesh = mesh_node.mesh
		if not (mesh is ArrayMesh):
			continue
		var relieved := 0
		var rebuilt := ArrayMesh.new()
		for surface in mesh.get_surface_count():
			var material := mesh.surface_get_material(surface)
			var arrays := mesh.surface_get_arrays(surface)
			if material != null and FLUSH_SURFACES.has(String(material.resource_name)):
				var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
				var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
				if normals.size() == vertices.size():
					var relief := SURFACE_RELIEF * (1.0 + float(FLUSH_SURFACES.find(String(material.resource_name))))
					# Fixed spread rather than a ladder: two parts of different
					# materials must not land on the same offset by accident.
					relief += 0.00004 * float(absi(String(mesh_node.name).hash() + surface * 7919) % 23)
					for index in vertices.size():
						vertices[index] += normals[index] * relief
					arrays[Mesh.ARRAY_VERTEX] = vertices
					relieved += 1
			rebuilt.add_surface_from_arrays(mesh.surface_get_primitive_type(surface), arrays)
			rebuilt.surface_set_material(rebuilt.get_surface_count() - 1, material)
		if relieved > 0:
			mesh_node.mesh = rebuilt
			mesh_node.set_meta(&"flush_relief", relieved)


## The model ships a closed shell: a separate roof panel, roof equipment boxes
## and ceiling fixtures. The camera looks into the car from above, so those
## meshes are removed from the scene outright (deleted, not merely hidden) - the
## car then really has no roof for the renderer, the physics or the draw list.
const ROOF_SURFACES: Array[String] = ["Roof_Grey", "Roof_Equipment", "Underframe"]


func _remove_train_roof(root: Node3D) -> void:
	if root == null:
		return
	var doomed: Array[Node] = []
	for node in root.find_children("*", "MeshInstance3D", true, false):
		var name_l := String(node.name).to_lower()
		if name_l.ends_with("_roof") or name_l.ends_with("_lighting") \
				or name_l.ends_with("_displays"):
			doomed.append(node)
	for node in doomed:
		var parent := node.get_parent()
		if parent != null:
			parent.remove_child(node)
		node.queue_free()
	# The roof surface is part of the body shell, so drop those triangles with
	# the surfaces they belong to.
	for node in root.find_children("*", "MeshInstance3D", true, false):
		var mi := node as MeshInstance3D
		if mi.mesh == null or not String(mi.name).ends_with("_Body"):
			continue
		var rebuilt := ArrayMesh.new()
		var removed_surfaces := false
		for surface in mi.mesh.get_surface_count():
			var material := mi.mesh.surface_get_material(surface)
			if material is BaseMaterial3D \
					and ROOF_SURFACES.has(String((material as BaseMaterial3D).resource_name)):
				removed_surfaces = true
				continue
			rebuilt.add_surface_from_arrays(
				mi.mesh.surface_get_primitive_type(surface),
				mi.mesh.surface_get_arrays(surface))
			rebuilt.surface_set_material(rebuilt.get_surface_count() - 1, material)
		if removed_surfaces and rebuilt.get_surface_count() > 0:
			mi.mesh = rebuilt


## The platform edge is a silent invisible wall. This area runs along it and
## warns the player before they get pinned against the train side.
var _whistle_zone: Area3D
var _whistle_player: AudioStreamPlayer3D
var _whistle_timer := 0.0
var _whistle_hall: Node3D


## Shadow sources. Only the light that actually lights the place the player is
## standing in may cast shadows: a second shadow light on the other side of the
## carriage threw the silhouettes against the light and read as a bug.
var _car_shadow_lights: Array[SpotLight3D] = []
var _station_shadow_lights: Array[Light3D] = []
var _map_shadow_lights: Array[Light3D] = []
var _shadow_inside := false
var _shadow_level := -99
var _shadow_car_cell := -999


func _setup_shadow_lights() -> void:
	_car_shadow_lights.clear()
	if train != null:
		var spots: Array[SpotLight3D] = []
		for node in train.find_children("*", "SpotLight3D", true, false):
			spots.append(node as SpotLight3D)
		for index in spots.size():
			if index % 3 == 1:
				_car_shadow_lights.append(spots[index])
			else:
				spots[index].shadow_enabled = false
	_station_shadow_lights.clear()
	if station != null:
		for node in station.find_children("*", "Light3D", true, false):
			var light := node as Light3D
			if light.shadow_enabled:
				_station_shadow_lights.append(light)
	_shadow_inside = false
	_shadow_level = -99
	_update_shadow_lights()


## True when the student stands between the carriage walls.
func _player_inside_car() -> bool:
	if _player == null:
		return false
	return _player.global_position.x > -1.40


func _update_shadow_lights() -> void:
	var inside := _player_inside_car()
	var cell := floori(_player.global_position.z / 2.0) if inside else -999
	var station_changed := inside != _shadow_inside or _route_level != _shadow_level
	if not station_changed and cell == _shadow_car_cell:
		return
	_shadow_inside = inside
	_shadow_level = _route_level
	_shadow_car_cell = cell
	for spot in _car_shadow_lights:
		spot.shadow_enabled = inside and absf(spot.global_position.z - cell * 2.0) <= 14.0
	if not station_changed:
		return
	for light in _station_shadow_lights:
		if inside or _route_level != 0:
			light.shadow_enabled = false
		else:
			light.shadow_enabled = true
	var alive: Array[Light3D] = []
	for light in _map_shadow_lights:
		if is_instance_valid(light):
			alive.append(light)
	_map_shadow_lights = alive
	var active_map := _station_map_root
	for light in _map_shadow_lights:
		var own_map := false
		if active_map != null and active_map.is_ancestor_of(light):
			own_map = true
		if inside or _route_level == 0 or not own_map:
			light.shadow_enabled = false
		else:
			light.shadow_enabled = true


func _build_whistle() -> void:
	_whistle_zone = Area3D.new()
	_whistle_zone.name = "PlatformWhistleZone"
	_whistle_zone.collision_layer = 0
	_whistle_zone.collision_mask = _player.collision_layer
	_whistle_zone.monitoring = true
	var shape_node := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(1.0, 2.0, 70.0)
	shape_node.shape = box
	_whistle_zone.add_child(shape_node)
	_whistle_player = AudioStreamPlayer3D.new()
	_whistle_player.name = "Whistle"
	_whistle_player.stream = _whistle_stream()
	_whistle_player.bus = &"SFX"
	_whistle_player.unit_size = 6.0
	_whistle_player.max_distance = 24.0
	_whistle_zone.add_child(_whistle_player)
	add_child(_whistle_zone)
	_position_whistle_zone()


func _whistle_stream() -> AudioStream:
	if ResourceLoader.exists("res://audio/whistle.wav"):
		return load("res://audio/whistle.wav")
	return _make_whistle_stream()


func _make_whistle_stream() -> AudioStreamWAV:
	var rate := 44100
	var seconds := 0.6
	var frames := int(rate * seconds)
	var data := PackedByteArray()
	data.resize(frames * 2)
	for i in frames:
		var t := float(i) / float(rate)
		var fade := 1.0
		if t < 0.04:
			fade = t / 0.04
		elif t > seconds - 0.25:
			fade = (seconds - t) / 0.25
		var vibrato := sin(TAU * 5.5 * t) * 60.0
		var sample := sin(TAU * (3000.0 + vibrato) * t) * 0.5 * fade
		var value := int(clampf(sample, -1.0, 1.0) * 32767.0)
		data.encode_s16(i * 2, value)
	var stream := AudioStreamWAV.new()
	stream.format = AudioStreamWAV.FORMAT_16_BITS
	stream.mix_rate = rate
	stream.stereo = false
	stream.data = data
	return stream


func _position_whistle_zone() -> void:
	if _whistle_zone == null:
		return
	var hall := _current_hall()
	_whistle_hall = hall
	var floor_y := 1.10
	var edge := -1.45
	var length := 80.0
	if hall is StationMap:
		floor_y = float((hall as StationMap).floor_y)
		edge = float((hall as StationMap).platform_edge_x)
		length = float((hall as StationMap).platform_length)
	_whistle_zone.position = Vector3(edge - 0.5, floor_y + 1.0, 0.0)
	var shape_node := _whistle_zone.get_child(0) as CollisionShape3D
	if shape_node != null:
		var box := shape_node.shape as BoxShape3D
		box.size = Vector3(1.0, 2.0, length - 10.0)


func _update_whistle(delta: float) -> void:
	if _whistle_zone == null or _whistle_player == null or _player == null:
		return
	if _current_hall() != _whistle_hall:
		_position_whistle_zone()
	var inside := _whistle_zone.overlaps_body(_player)
	var train_at_platform: bool = absf(train.position.z) < 1.0
	var doors_open: bool = bool(_door_open["left"]) or bool(_door_open["right"])
	var silent := false
	if train_at_platform and doors_open:
		silent = true
	if not inside:
		_whistle_timer = 0.0
		_whistle_player.stop()
		return
	if silent:
		_whistle_timer = 0.0
		_whistle_player.stop()
		return
	_whistle_timer -= delta
	if _whistle_timer <= 0.0:
		_whistle_player.play()
		_whistle_timer = 3.0
		if not _won and not passage.busy and not Dialogue.blocks_gameplay():
			damage_system.station_whistle()


## Exactly two long lines live at the ceiling of the car: the solid black top
## rail of the trim and the translucent copy of it from the near-shell ghost.
## They are cut out of those two meshes by height; every window frame, door and
## panel below the line stays exactly as authored.
const CEILING_LINE_CUT := 3.30


func _strip_ceiling_lines() -> void:
	for node in _find_meshes(train):
		var name := String(node.name)
		var is_trim := name.ends_with("_Trim")
		var is_trim_ghost := false
		var parent := node.get_parent()
		if parent != null:
			if String(parent.name).ends_with("_Trim"):
				is_trim_ghost = true
		if not is_trim and not is_trim_ghost:
			continue
		var mesh: Mesh = node.mesh
		if not (mesh is ArrayMesh):
			continue
		var to_world := node.global_transform
		var rebuilt := ArrayMesh.new()
		var removed := 0
		for surface in mesh.get_surface_count():
			var arrays := mesh.surface_get_arrays(surface)
			var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] \
					if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
			var kept := PackedInt32Array()
			var corners := indices.size() if not indices.is_empty() else vertices.size()
			for corner in range(0, corners - 2, 3):
				var ia := indices[corner] if not indices.is_empty() else corner
				var ib := indices[corner + 1] if not indices.is_empty() else corner + 1
				var ic := indices[corner + 2] if not indices.is_empty() else corner + 2
				var centre := to_world * ((vertices[ia] + vertices[ib] + vertices[ic]) / 3.0)
				if centre.y > CEILING_LINE_CUT:
					removed += 1
					continue
				kept.append_array([ia, ib, ic])
			if kept.is_empty():
				continue
			arrays[Mesh.ARRAY_INDEX] = kept
			rebuilt.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			rebuilt.surface_set_material(rebuilt.get_surface_count() - 1, mesh.surface_get_material(surface))
		if removed > 0:
			node.mesh = rebuilt


func _apply_cutaway() -> void:
	var invisible := StandardMaterial3D.new()
	invisible.resource_name = "Cutaway_Hidden"
	invisible.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	invisible.albedo_color = Color(0.0, 0.0, 0.0, 0.0)
	invisible.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	invisible.cull_mode = BaseMaterial3D.CULL_DISABLED
	# The near-side glass now sits between the camera and the student; a hidden
	# surface must not punch a hole in the depth buffer where it used to be.
	invisible.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED

	for mesh_node in _find_meshes(train):
		var mesh: Mesh = mesh_node.mesh
		if not (mesh is ArrayMesh):
			continue
		var hidden_count := 0
		var is_body := String(mesh_node.name).ends_with("_Body")
		for surface in mesh.get_surface_count():
			var material := mesh.surface_get_material(surface)
			if material == null:
				continue
			var surface_name := String(material.resource_name)
			if HIDDEN_SURFACES.has(surface_name) or (is_body and BODY_HIDDEN_SURFACES.has(surface_name)):
				mesh_node.set_surface_override_material(surface, invisible)
				hidden_count += 1
		if hidden_count > 0:
			# The hidden shell no longer casts shadows, otherwise the car would
			# be a dark box under the platform light.
			mesh_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if String(mesh_node.name).ends_with("_Roof"):
			mesh_node.visible = false


func _find_meshes(node: Node) -> Array[MeshInstance3D]:
	var meshes: Array[MeshInstance3D] = []
	if node is MeshInstance3D and node.mesh:
		meshes.append(node)
	for child in node.get_children():
		meshes.append_array(_find_meshes(child))
	return meshes


## The car is modelled as a closed shell, and a 45 degree camera sits outside
## it: the near wall covers the student and the near bench covers the student's
## legs. Both halves live in one mesh per car, so each shell surface is split
## here at load time: the far half stays on the node with its authored material,
## the near half is dropped for good - no translucent copy, no ghost, no bars.
func _ghost_near_side() -> void:
	if is_zero_approx(_camera_side):
		return

	var ghost_materials := {}
	for mesh_node in _find_meshes(train):
		var mesh: Mesh = mesh_node.mesh
		var has_shell := false
		for surface in mesh.get_surface_count():
			var source := mesh.surface_get_material(surface)
			if source and CUT_SURFACES.has(String(source.resource_name)):
				has_shell = true
				break
		if not has_shell:
			continue

		var to_world := mesh_node.global_transform
		var far_mesh := ArrayMesh.new()
		var near_mesh := ArrayMesh.new()

		for surface in mesh.get_surface_count():
			var material := mesh.surface_get_material(surface)
			var arrays := mesh.surface_get_arrays(surface)
			if material != null and CUT_SURFACES.has(String(material.resource_name)):
				var split := _split_near_triangles(arrays, to_world)
				var near_arrays: Array = split["near"]
				var far_arrays: Array = split["far"]
				var near_index: PackedInt32Array = near_arrays[Mesh.ARRAY_INDEX]
				var far_index: PackedInt32Array = far_arrays[Mesh.ARRAY_INDEX]
				if not near_index.is_empty():
					if not ghost_materials.has(material):
						ghost_materials[material] = _ghost_material(material)
					near_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, near_arrays)
					near_mesh.surface_set_material(near_mesh.get_surface_count() - 1, ghost_materials[material])
				if far_index.is_empty():
					continue
				arrays = far_arrays
			far_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			far_mesh.surface_set_material(far_mesh.get_surface_count() - 1, material)

		# The far half no longer matches the authored shell, and a half wall
		# casting a full shadow would black out the aisle.
		mesh_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mesh_node.mesh = far_mesh

		if near_mesh.get_surface_count() > 0 \
				and not String(mesh_node.name).ends_with("_Handrails"):
			var ghost := MeshInstance3D.new()
			ghost.name = "NearShell"
			ghost.mesh = near_mesh
			ghost.layers = mesh_node.layers
			ghost.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			mesh_node.add_child(ghost)



## Splits one surface's triangles by the camera side. Both halves reuse the
## original vertex arrays and only swap the index buffer, so nothing is copied
## per vertex and the far half renders exactly as authored.
func _split_near_triangles(arrays: Array, to_world: Transform3D) -> Dictionary:
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null \
			else PackedInt32Array()
	var near := PackedInt32Array()
	var far := PackedInt32Array()

	if indices.is_empty():
		# Unindexed surfaces are plain triangle soup.
		for vertex in range(0, vertices.size() - 2, 3):
			if _is_far_triangle(vertices[vertex], vertices[vertex + 1], vertices[vertex + 2], to_world):
				far.append_array([vertex, vertex + 1, vertex + 2])
			else:
				near.append_array([vertex, vertex + 1, vertex + 2])
	else:
		for corner in range(0, indices.size() - 2, 3):
			var a := indices[corner]
			var b := indices[corner + 1]
			var c := indices[corner + 2]
			if _is_far_triangle(vertices[a], vertices[b], vertices[c], to_world):
				far.append_array([a, b, c])
			else:
				near.append_array([a, b, c])

	var near_arrays := arrays.duplicate()
	near_arrays[Mesh.ARRAY_INDEX] = near
	arrays[Mesh.ARRAY_INDEX] = far
	return {"near": near_arrays, "far": arrays}


## A translucent copy of an authored material, lifted towards a pale blue so a
## dark body reads as glass instead of a smear. Transparent surfaces do not
## write depth in Godot, so a ghost never hides the student standing behind it.
func _ghost_material(source: Material) -> StandardMaterial3D:
	var tint := Color(0.55, 0.62, 0.72)
	var metallic := 0.0
	var roughness := 0.8
	if source is BaseMaterial3D:
		var base := source as BaseMaterial3D
		tint = base.albedo_color
		metallic = base.metallic
		roughness = base.roughness
	tint = tint.lerp(Color(0.62, 0.7, 0.82), 0.45)

	var surface_name := String(source.resource_name)
	var alpha: float = GHOST_ALPHA.get(surface_name, GHOST_ALPHA_FALLBACK)

	var ghost := StandardMaterial3D.new()
	ghost.resource_name = "%s_Near" % surface_name
	ghost.albedo_color = Color(tint.r, tint.g, tint.b, alpha)
	ghost.metallic = metallic
	ghost.roughness = roughness
	ghost.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ghost.cull_mode = BaseMaterial3D.CULL_DISABLED if CAR_WALL_SURFACES.has(surface_name) \
			else BaseMaterial3D.CULL_BACK
	# All the ghosts sit at almost the same distance from the camera, so their
	# depth order flips constantly while the student moves - which reads as the
	# whole car shimmering. A fixed order per material stops that, and two pieces
	# of the same material blend the same either way.
	ghost.render_priority = maxi(0, CUT_SURFACES.find(surface_name))
	_ghost_materials.append(ghost)
	return ghost


## The wall quad was authored with one face per skin; from some camera angles a
## single triangle disappeared along the diagonal. The authored wall surfaces
## are opaque, so render both windings for the wall/trim skins. Glass keeps its
## own transparent material and is not touched.
func _make_walls_double_sided() -> void:
	for mesh_node in _find_meshes(train):
		if String(mesh_node.name) == "NearShell":
			continue
		var mesh: Mesh = mesh_node.mesh
		for surface in mesh.get_surface_count():
			var source := mesh.surface_get_material(surface) as BaseMaterial3D
			if source == null or not CAR_WALL_SURFACES.has(String(source.resource_name)):
				continue
			var wall := source.duplicate() as BaseMaterial3D
			wall.cull_mode = BaseMaterial3D.CULL_DISABLED
			wall.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED
			mesh_node.set_surface_override_material(surface, wall)


func _is_far_triangle(a: Vector3, b: Vector3, c: Vector3, to_world: Transform3D) -> bool:
	var centre := (a + b + c) / 3.0
	return (to_world * centre).x * _camera_side <= CUT_X


## The model ships collision preview meshes ("*_Seats-col") that are fully
## transparent but still cast a real shadow over the benches. Their collisions
## live on separate StaticBody3D nodes, so the meshes themselves can go.
func _hide_invisible_helpers() -> void:
	for mesh_node in _find_meshes(train):
		var mesh: Mesh = mesh_node.mesh
		if mesh.get_surface_count() == 0:
			continue
		var draws_something := false
		for surface in mesh.get_surface_count():
			var material := mesh.surface_get_material(surface)
			if material is BaseMaterial3D and (material as BaseMaterial3D).albedo_color.a < 0.02:
				continue
			draws_something = true
		if not draws_something:
			mesh_node.visible = false


## The roof hatch is a dark box above the aisle that reads as a loose crate once
## the ceiling is cut away. Drop its triangles from each car body; the roof,
## ducts, AC blocks and all lights are untouched.
func _remove_roof_hatches() -> void:
	var boxes: Array[AABB] = [AABB(Vector3(-0.37, 3.60, -0.48),
			Vector3(0.74, 0.07, 0.96))]
	for node in _find_meshes(train):
		if String(node.name).ends_with("_Body"):
			_strip_mesh_boxes(node, boxes)


## Drop every triangle whose centre falls inside one of [param boxes].
## The dark ceiling diffusers between the LED lines hang over the aisle and
## read as hatch covers. Drop the plates and slats; they are trim, not lights.
func _remove_ceiling_boxes() -> void:
	var boxes: Array[AABB] = []
	for z in [-7.0, -3.5, 0.0, 3.5, 7.0]:
		boxes.append(AABB(Vector3(-0.36, 3.35, z - 0.16),
				Vector3(0.72, 0.08, 0.32)))
	for node in _find_meshes(train):
		if String(node.name).ends_with("_Interior"):
			_strip_mesh_boxes(node, boxes)


## The door displays keep their black housing in the trim mesh even after the
## green digits are faded, and the housing reads as a box above the doorway.
func _remove_display_panels() -> void:
	var boxes: Array[AABB] = []
	for side in [-1.0, 1.0]:
		for z in [-7.35, -2.45, 2.45, 7.35]:
			boxes.append(AABB(Vector3(side * 1.25 - 0.035, 3.12, z - 0.36),
					Vector3(0.07, 0.26, 0.72)))
	for node in _find_meshes(train):
		if String(node.name).ends_with("_Trim"):
			_strip_mesh_boxes(node, boxes)


## The sign sits on the inside of each platform-side (left) door header, facing
## the camera. A low-resolution viewport gives the letters their LED pixel grid;
## the shader turns that texture into glowing green dots.
func _build_station_signs() -> void:
	var metro := train.get_node_or_null("MetroTrain_4Cars")
	if metro == null:
		return

	var viewport := SubViewport.new()
	viewport.name = "StationSignViewport"
	viewport.size = STATION_SIGN_PIXELS
	viewport.disable_3d = true
	viewport.transparent_bg = false
	viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
	_station_sign_viewport = viewport
	viewport.gui_disable_input = true
	viewport.msaa_2d = Viewport.MSAA_DISABLED
	viewport.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	add_child(viewport)

	var black := ColorRect.new()
	black.color = Color(0.0, 0.0, 0.0, 1.0)
	black.mouse_filter = Control.MOUSE_FILTER_IGNORE
	viewport.add_child(black)
	black.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	var font := SystemFont.new()
	font.font_names = PackedStringArray(["DejaVu Sans Mono", "Liberation Mono", "Noto Sans Mono"])
	font.font_weight = 700
	var label := Label.new()
	label.name = "Text"
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.autowrap_mode = TextServer.AUTOWRAP_OFF
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_font_override("font", font)
	label.add_theme_font_size_override("font_size", STATION_SIGN_FONT_SIZE)
	label.add_theme_color_override("font_color", Color(0.22, 1.0, 0.36))
	var once := _station_sign_text + STATION_SIGN_GAP
	label.text = once + once
	var cycle := font.get_string_size(once, HORIZONTAL_ALIGNMENT_LEFT, -1,
			STATION_SIGN_FONT_SIZE).x
	if cycle <= 0.0:
		cycle = float(STATION_SIGN_PIXELS.x)
	_station_sign_cycle = cycle
	_station_sign_x = 0.0
	label.position = Vector2.ZERO
	label.size = Vector2(cycle * 2.0 + 20.0, float(STATION_SIGN_PIXELS.y))
	viewport.add_child(label)
	_station_sign_label = label

	var material := ShaderMaterial.new()
	material.shader = load("res://led_sign.gdshader")
	material.set_shader_parameter("led_texture", viewport.get_texture())
	material.set_shader_parameter("led_grid", Vector2(96.0, 26.0))
	material.set_shader_parameter("led_color", Color(0.22, 1.0, 0.36))
	material.set_shader_parameter("led_gain", 2.4)

	var quad := QuadMesh.new()
	quad.size = STATION_SIGN_SIZE
	quad.material = material

	var frame_material := StandardMaterial3D.new()
	frame_material.albedo_color = Color(0.012, 0.016, 0.014)
	frame_material.roughness = 0.7
	var frame_box := BoxMesh.new()
	frame_box.size = Vector3(0.035, 0.30, 1.02)
	frame_box.material = frame_material

	for car in metro.get_children():
		if not String(car.name).begins_with("Car_"):
			continue
		var car_node := car as Node3D
		if car_node == null:
			continue
		for z in [-7.35, -2.45, 2.45, 7.35]:
			var frame := MeshInstance3D.new()
			frame.name = "StationSignFrame"
			frame.set_meta(&"route_header_frame", true)
			frame.mesh = frame_box
			frame.position = Vector3(-1.245, 3.235, z)
			frame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			car_node.add_child(frame)

			var sign := MeshInstance3D.new()
			sign.name = "StationSign"
			sign.set_meta(&"route_header_sign", true)
			sign.mesh = quad
			sign.position = Vector3(-1.226, 3.235, z)
			sign.rotation_degrees = Vector3(0.0, 90.0, 0.0)
			sign.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			car_node.add_child(sign)


## The roof and ceiling are cut away so the 45 degree camera can look down into
## the aisle. Everything that was mounted up there then floats in mid air over
## the student - the LED station signs, the door displays, the light housings,
## hatches and diffusers - and only clutters the shot. Drop every train mesh
## whose whole bounding box lives in the ceiling zone; walls, trim, seats,
## floor and handrails all reach well below it and stay untouched.
const ROOF_CLEAR_BOTTOM := 3.0


## Removes the triangles of [param node] that sit above [param world_y] (world
## space), keeping the lower part of the mesh. Used for the grab rails: the
## horizontal ceiling rail and its brackets go, the vertical poles stay.
func _strip_mesh_above(node: MeshInstance3D, world_y: float) -> void:
	var mesh: Mesh = node.mesh
	if mesh == null:
		return
	var inverse := node.global_transform.affine_inverse()
	var lo := Vector3(-50.0, world_y, -200.0)
	var hi := Vector3(50.0, world_y + 20.0, 200.0)
	var mn := Vector3(INF, INF, INF)
	var mx := Vector3(-INF, -INF, -INF)
	for x in [lo.x, hi.x]:
		for y in [lo.y, hi.y]:
			for z in [lo.z, hi.z]:
				var p: Vector3 = inverse * Vector3(x, y, z)
				mn = mn.min(p)
				mx = mx.max(p)
	_strip_mesh_boxes(node, [AABB(mn, mx - mn)])


func _clear_train_roof() -> void:
	for mesh_node in _find_meshes(train):
		var mesh: Mesh = mesh_node.mesh
		if mesh == null:
			continue
		# The green route header is the one element that belongs up there: it is
		# what tells the player where the train is going, so it stays.
		if mesh_node.has_meta(&"route_header_sign"):
			continue
		var bounds: AABB = mesh_node.global_transform * mesh.get_aabb()
		if bounds.position.y < ROOF_CLEAR_BOTTOM:
			continue
		mesh_node.visible = false
		mesh_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _tick_station_sign(delta: float) -> void:
	if _station_sign_label == null or _station_sign_cycle <= 0.0:
		return
	_station_sign_x -= STATION_SIGN_SPEED * delta
	while _station_sign_x <= -_station_sign_cycle:
		_station_sign_x += _station_sign_cycle
	_station_sign_refresh_left -= delta
	if _station_sign_refresh_left <= 0.0 and train.is_visible_in_tree():
		_station_sign_refresh_left = STATION_SIGN_REFRESH
		_station_sign_label.position.x = _station_sign_x
		_station_sign_viewport.render_target_update_mode = SubViewport.UPDATE_ONCE


## The LED header above the doors follows the route. The physical hall is still
## the Raiymbek model, but the station name shown to the player changes with the
## level so the 12-station list reads correctly in-game.
func _set_station_sign_name(station_name: String) -> void:
	if _station_sign_label == null or station_name.is_empty():
		return
	_station_sign_text = "СТАНЦИЯ " + station_name.to_upper()
	var once := _station_sign_text + STATION_SIGN_GAP
	_station_sign_label.text = once + once
	var font := _station_sign_label.get_theme_font("font")
	var cycle := float(STATION_SIGN_PIXELS.x)
	if font != null:
		cycle = font.get_string_size(once, HORIZONTAL_ALIGNMENT_LEFT, -1,
				STATION_SIGN_FONT_SIZE).x
	_station_sign_cycle = maxf(cycle, 1.0)
	_station_sign_x = 0.0
	_station_sign_label.position = Vector2.ZERO
	_station_sign_viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
	_station_sign_label.size = Vector2(
		_station_sign_cycle * 2.0 + 20.0, float(STATION_SIGN_PIXELS.y)
	)


func _strip_mesh_boxes(node: MeshInstance3D, boxes: Array[AABB]) -> void:
	var mesh := node.mesh
	if mesh == null:
		return
	var stripped := ArrayMesh.new()
	var removed := 0
	for surface in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(surface)
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] \
				if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
		var kept := PackedInt32Array()
		var corners := indices.size() if not indices.is_empty() else vertices.size()
		for corner in range(0, corners - 2, 3):
			var ia := indices[corner] if not indices.is_empty() else corner
			var ib := indices[corner + 1] if not indices.is_empty() else corner + 1
			var ic := indices[corner + 2] if not indices.is_empty() else corner + 2
			var centre := (vertices[ia] + vertices[ib] + vertices[ic]) / 3.0
			if boxes.any(func(box: AABB) -> bool: return box.has_point(centre)):
				removed += 1
				continue
			kept.append_array([ia, ib, ic])
		if kept.is_empty():
			continue
		arrays[Mesh.ARRAY_INDEX] = kept
		stripped.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		stripped.surface_set_material(stripped.get_surface_count() - 1,
				mesh.surface_get_material(surface))
	if removed > 0:
		node.mesh = stripped


## The two long ceiling stripes - the display/hatch bar and the LED lamp - cross
## the top of the shot, so they are switched off entirely (alpha 0, still there
## for the , . keys). What is left above the windows is the car itself.
func _fade_ceiling_fixtures() -> void:
	var faded := {}
	for pattern in ["*_Displays", "*_Lighting"]:
		for node in train.find_children(pattern, "", true, false):
			if not node is MeshInstance3D:
				continue
			var mesh_node := node as MeshInstance3D
			var mesh: Mesh = mesh_node.mesh
			mesh_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			for surface in mesh.get_surface_count():
				var material := mesh.surface_get_material(surface)
				if material == null:
					continue
				if not faded.has(material):
					faded[material] = _faded_material(material)
				mesh_node.set_surface_override_material(surface, faded[material])


## A 20 percent copy of a lamp or hatch surface. Unshaded, so a thin strip reads
## as evenly dim instead of picking up weird highlights, and never writing depth,
## so it cannot punch a hole in the student standing under it.
func _faded_material(source: Material) -> StandardMaterial3D:
	var tint := Color(0.8, 0.85, 0.9)
	if source is BaseMaterial3D:
		tint = (source as BaseMaterial3D).albedo_color

	var faded := StandardMaterial3D.new()
	faded.resource_name = "%s_Faded" % source.resource_name
	faded.albedo_color = Color(tint.r, tint.g, tint.b, FIXTURE_ALPHA)
	faded.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	faded.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	faded.cull_mode = BaseMaterial3D.CULL_DISABLED
	# Draw after the ghost shell, so the two translucent groups never swap order.
	faded.render_priority = 40
	_faded_materials.append(faded)
	return faded


# --- station -------------------------------------------------------------

## The station the train stands at. From this side view the far platform is the
## backdrop behind the opened car; the near one is only a narrow boarding strip,
## because anything wider there would fill the foreground of the shot.
func _build_station() -> void:
	var concrete := _plain_material(Color(0.115, 0.125, 0.145), 0.9)
	var wall := _plain_material(Color(0.07, 0.075, 0.09), 0.95)
	var safety := _plain_material(Color(0.85, 0.7, 0.12), 0.55)
	var ground := _plain_material(Color(0.055, 0.06, 0.07), 0.98)
	var length := 100.0

	# A floor under everything: the frame reaches past the platform, and without
	# this the bottom edge of the shot is empty background.
	_station_box(Vector3(30.0, 0.4, length), Vector3(0.0, -0.2, 0.0), ground)

	# Far side: full platform plus the station wall that closes the backdrop.
	_station_box(Vector3(4.0, 0.4, length), Vector3(-3.4, 0.9, 0.0), concrete)
	_station_box(Vector3(0.16, 0.02, length), Vector3(-1.46, 1.11, 0.0), safety)
	_station_box(Vector3(0.4, 4.6, length), Vector3(-5.6, 3.4, 0.0), wall)

	# Near side: the platform the camera looks across. It is kept just below the
	# car floor so it can never cover the aisle, but wide enough to fill the frame.
	_station_box(Vector3(4.6, 0.4, length), Vector3(3.66, 0.82, 0.0), concrete)
	_station_box(Vector3(0.16, 0.02, length), Vector3(1.46, 1.03, 0.0), safety)


func _station_box(size: Vector3, position: Vector3, material: Material) -> void:
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh.material = material

	var body := StaticBody3D.new()
	body.position = position
	body.add_child(_mesh_instance(mesh))

	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	body.add_child(shape)

	add_child(body)


func _mesh_instance(mesh: Mesh) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	return instance


func _plain_material(color: Color, roughness: float) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = roughness
	return material


# --- station around the carriage ----------------------------------------

func _prepare_station() -> void:
	if station == null:
		return
	var collision := station.get_node_or_null("Collision") as Node3D
	if collision != null:
		collision.hide()
	_open_station_edge_guard()


## Preserve the GLBs and tune only active visual materials. The same material
## instance is reused on all surfaces with the same role in this hall.
func _fade_station_near_camera(root: Node3D, slug: String) -> void:
	var floor_y := STATION_HALL_FLOOR_Y
	var cutaway_enabled := true
	var clearance := STATION_CAMERA_CLEARANCE
	if root is StationMap:
		cutaway_enabled = root.camera_near_fade
		if root.camera_near_fade_distance > 0.0:
			clearance = root.camera_near_fade_distance
		floor_y = root.floor_y
	var materials := {}
	for node in root.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := node as MeshInstance3D
		if mesh_node.mesh == null or not mesh_node.is_visible_in_tree():
			continue
		var bounds: AABB = mesh_node.global_transform * mesh_node.mesh.get_aabb()
		var name := String(mesh_node.name)
		var name_lower := name.to_lower()
		if slug == "qalqaman" and name_lower.begins_with("anno_"):
			mesh_node.hide()
			continue
		var floor_surface := bounds.end.y < floor_y + 2.0 and "floor" in name_lower
		# Keep columns and their facings solid, including piers named as walls.
		var eligible := cutaway_enabled and bounds.end.y > floor_y + 0.12 \
			and not STATION_VISIBILITY.is_roof(slug, name) and not STATION_VISIBILITY.is_support(slug, name)
		var wall := eligible and ("wall" in name_lower or "mural" in name_lower)
		var overhead := eligible and STATION_VISIBILITY.is_gallery_overhang(slug, name)
		var cutaway := wall or overhead or (eligible and STATION_VISIBILITY.is_wall_detail(slug, name))
		for surface in mesh_node.mesh.get_surface_count():
			var base := mesh_node.get_active_material(surface) as BaseMaterial3D
			if base == null:
				continue
			var key := [base, cutaway, wall, overhead, floor_surface]
			var material: Material = materials.get(key, null)
			if material == null:
				var tuned := base.duplicate() as BaseMaterial3D
				tuned.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
				if floor_surface and tuned.roughness_texture == null and tuned.metallic < 0.1:
					tuned.roughness = maxf(tuned.roughness, 0.22)
				material = tuned
				if cutaway:
					material = _station_cutaway_material(tuned, clearance, floor_y, wall, overhead)
				if material is ShaderMaterial:
					# Keep the configured PBR source available to review tools.
					material.set_meta(&"station_preview_material", tuned)
				materials[key] = material
			mesh_node.set_surface_override_material(surface, material)


## Rebuilds one station material on the proximity shader, copying every property
## the hall actually uses (albedo texture/color and UV transform, normal map,
## metallic/roughness/AO, emission). Keep the alpha prepass on wall art, and
## leave other transparent materials on their authored render modes.
func _station_cutaway_material(base: BaseMaterial3D, clearance: float, floor_y: float,
		wall: bool, overhead: bool) -> Material:
	var alpha_prepass := base.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS
	if base.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED \
			or (base.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED and not alpha_prepass):
		return base
	var faded := ShaderMaterial.new()
	faded.shader = STATION_ALPHA_CUTAWAY_SHADER if alpha_prepass else STATION_FADE_SHADER
	faded.resource_name = "%s_StationCutaway" % base.resource_name
	faded.set_shader_parameter("clearance", clearance)
	faded.set_shader_parameter("floor_keep_y", floor_y + 0.05)
	faded.set_shader_parameter("wall_cutaway", wall)
	faded.set_shader_parameter("overhead_cutaway", overhead)
	faded.set_shader_parameter("albedo_color", base.albedo_color)
	faded.set_shader_parameter("specular_value", base.metallic_specular)
	faded.set_shader_parameter("use_vertex_color", base.vertex_color_use_as_albedo)
	faded.set_shader_parameter("ao_light_affect", base.ao_light_affect)
	faded.set_shader_parameter("coat_strength", base.clearcoat if base.clearcoat_enabled else 0.0)
	faded.set_shader_parameter("coat_roughness", base.clearcoat_roughness)
	faded.set_shader_parameter("uv_scale",
		Vector2(base.uv1_scale.x, base.uv1_scale.y))
	faded.set_shader_parameter("uv_offset",
		Vector2(base.uv1_offset.x, base.uv1_offset.y))
	if base.albedo_texture != null:
		faded.set_shader_parameter("albedo_texture", base.albedo_texture)
		faded.set_shader_parameter("use_albedo_texture", true)
	if base.normal_enabled and base.normal_texture != null:
		faded.set_shader_parameter("normal_texture", base.normal_texture)
		faded.set_shader_parameter("normal_scale", base.normal_scale)
	if base.metallic_texture != null:
		faded.set_shader_parameter("metallic_texture", base.metallic_texture)
		faded.set_shader_parameter("use_metallic_texture", true)
		faded.set_shader_parameter("metallic_texture_channel",
			base.metallic_texture_channel)
	if base.roughness_texture != null:
		faded.set_shader_parameter("roughness_texture", base.roughness_texture)
		faded.set_shader_parameter("use_roughness_texture", true)
		faded.set_shader_parameter("roughness_texture_channel",
			base.roughness_texture_channel)
	faded.set_shader_parameter("metallic_value", base.metallic)
	faded.set_shader_parameter("roughness_value", base.roughness)
	if base.ao_texture != null:
		faded.set_shader_parameter("ao_texture", base.ao_texture)
		faded.set_shader_parameter("use_ao_texture", true)
		faded.set_shader_parameter("ao_texture_channel", base.ao_texture_channel)
		faded.set_shader_parameter("ao_on_uv2", base.ao_on_uv2)
	if base.emission_enabled:
		faded.set_shader_parameter("emission_enabled", true)
		faded.set_shader_parameter("emission_color", base.emission)
		faded.set_shader_parameter("emission_energy",
			base.emission_energy_multiplier)
		if base.emission_texture != null:
			faded.set_shader_parameter("emission_texture", base.emission_texture)
			faded.set_shader_parameter("use_emission_texture", true)
	return faded


## The station asset ships a 1.3 m invisible guard along both platform edges.
## The near one runs straight through the train doorway: with it in place the
## student bumps into an invisible wall even with the doors open. Remove only
## the near half (local x > 0); the far guard stays so the player cannot walk off
## the opposite platform edge into the other pit.
func _open_station_edge_guard() -> void:
	var guard_root := station.get_node_or_null("Collision/EdgeGuard")
	if guard_root == null:
		push_warning("Station edge guard not found; checking without it")
		return
	for body in guard_root.find_children("*", "StaticBody3D", true, false):
		for child in body.find_children("*", "CollisionShape3D", true, false):
			var shape_node := child as CollisionShape3D
			var guard_shape := shape_node.shape as ConcavePolygonShape3D
			if guard_shape == null:
				continue
			var faces := guard_shape.get_faces()
			var kept := PackedVector3Array()
			for i in range(0, faces.size() - 2, 3):
				var a := faces[i]
				var b := faces[i + 1]
				var c := faces[i + 2]
				if (a.x + b.x + c.x) / 3.0 <= 0.0:
					kept.append(a)
					kept.append(b)
					kept.append(c)
			var cut_guard := ConcavePolygonShape3D.new()
			cut_guard.set_faces(kept)
			shape_node.shape = cut_guard

# --- doors ---------------------------------------------------------------

func _collect_doors() -> void:
	for instance in _find_meshes(train):
		var node_name := String(instance.name)
		if node_name.contains("DoorLeft_") or node_name.contains("DoorRight_"):
			_doors.append(instance)


## Inlaid brass chevrons mark the platform boarding points. Both door leaves
## supply the centre before any opening animation changes their positions.
func _mark_platform_doors() -> void:
	if station == null:
		return
	var marks: Array[Transform3D] = []
	for leaf in _doors:
		var leaf_name := String(leaf.name)
		if not (leaf_name.contains("DoorLeft") and leaf_name.ends_with("_A")):
			continue
		var other := leaf.get_parent().get_node_or_null(leaf_name.trim_suffix("_A") + "_B") as Node3D
		if other == null:
			continue
		var centre := station.to_local((leaf.global_position + other.global_position) * 0.5)
		for side in [-1.0, 1.0]:
			var point := Vector3(centre.x - 1.18, 0.009, centre.z + side * 0.105)
			marks.append(Transform3D(Basis(Vector3.UP, side * PI / 4.0), point))

	var brass := _plain_material(Color(0.85, 0.67, 0.31), 0.52)
	brass.metallic = 0.32
	brass.emission_enabled = true
	brass.emission = Color(0.35, 0.22, 0.07)
	brass.emission_energy_multiplier = 0.27
	var stroke := BoxMesh.new()
	stroke.size = Vector3(0.32, 0.008, 0.065)
	stroke.material = brass
	var mesh := MultiMesh.new()
	mesh.transform_format = MultiMesh.TRANSFORM_3D
	mesh.mesh = stroke
	mesh.instance_count = marks.size()
	for i in marks.size():
		mesh.set_instance_transform(i, marks[i])
	var inlays := MultiMeshInstance3D.new()
	inlays.name = "BoardingMarks"
	inlays.multimesh = mesh
	inlays.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	station.add_child(inlays)


## E opens/closes only the station-side (left) doors. At this station the train
## is berthed with its left wall to the platform; the camera-side right doors
## stay closed. The left clip is already stripped to the left tracks, so playing
## it cannot move the right leaves or their collision panel.
func _can_toggle_doors() -> bool:
	return _link_level < 0 and _departure_elapsed < 0.0 and not _train_away and not _arrival_in_progress


func _toggle_doors() -> void:
	if not _can_toggle_doors():
		return
	var side := "left"
	var door := _nearest_door(side)
	if door == null or _door_reach(door) > DOOR_REACH:
		return
	if _anim_player == null:
		return

	var opening: bool = not _door_open[side]
	if not opening and crowd_spawner != null and crowd_spawner.has_passengers_in_doorway():
		GameAudio.play("door_blocked", door)
		return
	_set_left_doors(opening)


# --- seats ----------------------------------------------------------------

## Finds every bench cushion in the train. Only the cushion top matters: the
## upward faces of the blue surface at seat height are grouped into cushions by
## their proximity, and each one gets an aisle spot to sit on and one to stand
## up into, both against the wall it belongs to.
func _collect_seats() -> void:
	_seats.clear()
	var cushions: Array[Dictionary] = []

	for mesh_node in _find_meshes(train):
		if not String(mesh_node.name).ends_with("_Seats"):
			continue
		var to_world := mesh_node.global_transform
		var mesh: Mesh = mesh_node.mesh
		for surface in mesh.get_surface_count():
			var material := mesh.surface_get_material(surface)
			if material == null or String(material.resource_name) != "Seat_Blue":
				continue
			var arrays := mesh.surface_get_arrays(surface)
			var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null \
					else PackedInt32Array()
			var corner_count := indices.size() if not indices.is_empty() else vertices.size()
			for corner in range(0, corner_count - 2, 3):
				var ia := indices[corner] if not indices.is_empty() else corner
				var ib := indices[corner + 1] if not indices.is_empty() else corner + 1
				var ic := indices[corner + 2] if not indices.is_empty() else corner + 2
				var a := to_world * vertices[ia]
				var b := to_world * vertices[ib]
				var c := to_world * vertices[ic]
				var normal := (b - a).cross(c - a)
				if normal.length_squared() < 0.000001:
					continue
				if normal.normalized().y < 0.85:
					continue
				var centre := (a + b + c) / 3.0
				if centre.y < SEAT_TOP_MIN or centre.y > SEAT_TOP_MAX:
					continue
				_merge_cushion(cushions, centre)

	for cushion in cushions:
		var centre: Vector3 = cushion["sum"] / float(cushion["count"])
		var side := signf(centre.x)
		if is_zero_approx(side):
			continue
		# A bench against the camera-side wall puts the passenger's back to the
		# shot; the far bench faces it. The seated row depends on that.
		_seats.append({
			"sit": Vector3(side * SEAT_SIT_OFFSET, CAR_FLOOR_Y, centre.z),
			"stand": Vector3(side * SEAT_STAND_OFFSET, CAR_FLOOR_Y, centre.z),
			"surface_y": centre.y,
			"back": side * _camera_side > 0.0,
		})


## One cushion is a quad split into two triangles, so a triangle joins an
## existing cushion when it lands within a few centimetres of it.
func _merge_cushion(cushions: Array[Dictionary], point: Vector3) -> void:
	for cushion in cushions:
		var sum: Vector3 = cushion["sum"]
		var count: int = cushion["count"]
		var centre := sum / float(count)
		if absf(centre.z - point.z) < SEAT_MERGE and absf(centre.x - point.x) < SEAT_MERGE:
			cushion["sum"] = sum + point
			cushion["count"] = count + 1
			return
	cushions.append({"sum": point, "count": 1})


## The exit has four free-standing balustrade posts and a top rail that read as
## loose pipes beside the train. Drop only their triangles from the exit mesh at
## load time: the arch, stairs, walls and everything else stay untouched, and
## there is no collision on these posts to change.
func _remove_exit_posts() -> void:
	if station == null:
		return
	var node := station.get_node_or_null("ExitZone") as MeshInstance3D
	if node == null or node.mesh == null:
		return
	var boxes: Array[AABB] = []
	for x in [-1.52, -0.18, 0.18, 1.52]:
		boxes.append(AABB(Vector3(x - 0.06, 0.04, 40.22 - 0.07),
				Vector3(0.12, 1.02, 0.14)))
	# The horizontal cap that tied the four posts together.
	boxes.append(AABB(Vector3(-1.61, 1.01, 40.22 - 0.07),
			Vector3(3.22, 0.10, 0.14)))

	var source := node.mesh
	var stripped := ArrayMesh.new()
	for surface in source.get_surface_count():
		var arrays := source.surface_get_arrays(surface)
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] \
				if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
		var kept := PackedInt32Array()
		var corners := indices.size() if not indices.is_empty() else vertices.size()
		for corner in range(0, corners - 2, 3):
			var ia := indices[corner] if not indices.is_empty() else corner
			var ib := indices[corner + 1] if not indices.is_empty() else corner + 1
			var ic := indices[corner + 2] if not indices.is_empty() else corner + 2
			var centre := (vertices[ia] + vertices[ib] + vertices[ic]) / 3.0
			var drop := false
			for box in boxes:
				if box.has_point(centre):
					drop = true
					break
			if not drop:
				kept.append_array([ia, ib, ic])
		if kept.is_empty():
			continue
		arrays[Mesh.ARRAY_INDEX] = kept
		stripped.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		stripped.surface_set_material(stripped.get_surface_count() - 1,
				source.surface_get_material(surface))
	node.mesh = stripped


## The ring prefab carries three markers per side, one group per pillar. Each
## marker records which way the seat faces; the existing sit animation picks its
## front, side or back seated row from that, and the stand spot is one step
## outward so the capsule never respawns inside the plinth.
func _collect_station_seats() -> void:
	_station_seats.clear()
	if station == null:
		return
	for node in station.find_children("*", "Marker3D", true, false):
		var marker := node as Marker3D
		if marker == null or not marker.is_in_group(&"station_sit"):
			continue
		var outward: Vector3 = marker.get_meta(&"outward", Vector3.ZERO)
		if outward.length_squared() < 0.5:
			continue
		var sit: Vector3 = marker.global_position
		_station_seats.append({
			"sit": sit,
			"stand": sit + outward * 0.55,
			"surface_y": sit.y,
			"back": bool(marker.get_meta(&"sit_back", false)),
			"side": int(marker.get_meta(&"sit_side", 0)),
			# The ring benches are shorter than the car cushions, so the car's
			# 0.10 m hip lift would leave the seated body floating above them.
			"lift": 0.0,
		})


## Nearest bench spot within arm's length, on either side of the aisle. Both
## rows can be sat on: the far bench is drawn solid and the near one is the
## ghosted shell, whose passenger is read from behind instead. The station's
## ring seats are searched in the same pass.
func _nearest_seat() -> Dictionary:
	var nearest := {}
	var best := SEAT_REACH
	var feet := _player.global_position
	var candidates: Array[Dictionary] = []
	if not _train_away and not _arrival_in_progress and is_player_inside_train():
		candidates = _seats
	elif _link_level < 0:
		candidates = _platform_seats(_current_hall())
	for seat in candidates:
		var sit: Vector3 = seat["sit"]
		var distance := Vector2(sit.x - feet.x, sit.z - feet.z).length()
		if distance >= best:
			continue
		if crowd_spawner != null and not crowd_spawner.is_seat_available(sit):
			continue
		best = distance
		nearest = seat
	return nearest


func _toggle_sit() -> void:
	if _player.is_seated():
		_player.stand_up(_stand_spot)
		if is_player_inside_train():
			if algorithm_scenarios.can_offer_seat(_occupied_seat):
				algorithm_scenarios.offer_seat(_occupied_seat)
			else:
				Dialogue.offer_elder_seat(_occupied_seat)
		_occupied_seat = {}
		return
	if not _player.can_sit():
		return
	var seat := _nearest_seat()
	if seat.is_empty():
		return
	_occupied_seat = seat
	_stand_spot = seat["stand"]
	_player.sit_down(seat["sit"], seat["back"], int(seat.get("side", 0)),
			float(seat.get("lift", NAN)), float(seat.get("surface_y", NAN)))


# --- animation players ---------------------------------------------------

## The authored clips are not usable as they are for this: Doors_Left_Open also
## writes a rest key on every right-hand leaf (the same is true the other way
## round), so two sides cannot animate at once, and Vibration pins every leaf
## too. Each player therefore gets a clip stripped down to the tracks it owns.
func _prepare_animations() -> void:
	if _anim_player == null:
		return

	var right_source := _anim_player.get_animation(DOOR_CLIPS["right"])
	var left_source := _anim_player.get_animation(DOOR_CLIPS["left"])
	if left_source != null:
		_set_clip(_anim_player, DOOR_CLIPS["left"], _strip_door_clip(left_source, "left"))
	if right_source != null:
		_near_doors = _clone_player(_anim_player, "NearDoorPlayer")
		_set_clip(_near_doors, DOOR_CLIPS["right"], _strip_door_clip(right_source, "right"))

	var vibration := _anim_player.get_animation(RUMBLE_CLIP)
	if vibration != null:
		_rumble = _clone_player(_anim_player, "RumblePlayer")
		_set_clip(_rumble, RUMBLE_CLIP, _make_rumble_clip(vibration))


func _set_clip(player: AnimationPlayer, clip_name: String, clip: Animation) -> void:
	var library := player.get_animation_library(&"")
	if library == null:
		library = AnimationLibrary.new()
		player.add_animation_library(&"", library)
	library.add_animation(clip_name, clip)


func _clone_player(source: AnimationPlayer, player_name: String) -> AnimationPlayer:
	var library := AnimationLibrary.new()
	for animation_name in source.get_animation_list():
		library.add_animation(animation_name, source.get_animation(animation_name))
	var clone := AnimationPlayer.new()
	clone.name = player_name
	clone.root_node = source.root_node
	clone.add_animation_library(&"", library)
	train.add_child(clone)
	return clone


func _strip_door_clip(source: Animation, side: String) -> Animation:
	var tokens := PackedStringArray()
	if side == "left":
		tokens = PackedStringArray(["DoorLeft_", "Doors_Left"])
	else:
		tokens = PackedStringArray(["DoorRight_", "Doors_Right"])
	var clip := Animation.new()
	clip.length = source.length
	clip.loop_mode = source.loop_mode

	for track in source.get_track_count():
		var path := source.track_get_path(track)
		var text := String(path)
		var keep := false
		for token in tokens:
			if text.contains(token):
				keep = true
				break
		if not keep:
			continue
		_copy_track(source, track, clip)
	return clip


## Only the car body bounces here: the door tracks of the authored clip would
## freeze every leaf at rest. The bob is amplified, or it is invisible.
func _make_rumble_clip(source: Animation) -> Animation:
	var clip := Animation.new()
	clip.length = source.length
	clip.loop_mode = Animation.LOOP_LINEAR

	for track in source.get_track_count():
		var path := source.track_get_path(track)
		if String(path) != TRAIN_ROOT_NODE:
			continue
		var type := source.track_get_type(track)
		var new_track := clip.add_track(type)
		clip.track_set_path(new_track, path)
		for key in source.track_get_key_count(track):
			var value = source.track_get_key_value(track, key)
			if value is Vector3:
				value = (value as Vector3) * RUMBLE_GAIN
			clip.track_insert_key(new_track, source.track_get_key_time(track, key), value)
	return clip


func _copy_track(source: Animation, track: int, target: Animation) -> void:
	var new_track := target.add_track(source.track_get_type(track))
	target.track_set_path(new_track, source.track_get_path(track))
	for key in source.track_get_key_count(track):
		target.track_insert_key(new_track, source.track_get_key_time(track, key),
				source.track_get_key_value(track, key))


## Nearest door of one wall: "left" or "right" as the model names them.
func _nearest_door(side: String) -> MeshInstance3D:
	var nearest: MeshInstance3D = null
	var best := INF
	for door in _doors:
		if String(door.name).contains("DoorLeft") != (side == "left"):
			continue
		var distance := _door_reach(door)
		if distance < best:
			best = distance
			nearest = door
	return nearest


## The doors are across the car, so only the distance along it counts.
func _door_reach(door: MeshInstance3D) -> float:
	return absf(door.global_position.z - _player.global_position.z)


# --- HUD -----------------------------------------------------------------

func _update_hud() -> void:
	if _won:
		return
	var station_name := ride.get_station_name().to_upper()
	if _arrival_in_progress:
		progress_label.text = "%s   /   TRAIN ARRIVING" % station_name
		prompt_label.visible = false
		return
	var z := _player.global_position.z
	var car := clampi(int((CAR_HALF_LENGTH - z) / CAR_PITCH) + 1, 1, 4)

	if _player.position.x < -1.48:
		progress_label.text = "%s   /   PLATFORM 1" % station_name
	else:
		progress_label.text = "CAR %d / 4" % car

	var door := _nearest_door("left")
	var near_door := door != null and _door_reach(door) < DOOR_REACH

	var prompts: Array[String] = []
	var aboard := is_player_inside_train()
	if (aboard or _link_level < 0) \
			and platform_power_banks.nearby(_player.global_position, aboard) >= 0:
		if player_stats.headphones.charge < player_stats.headphones.MAX_CHARGE:
			prompts.append("E  —  зарядить наушники (+%d%%)" % roundi(player_stats.power_bank_restore))
		else:
			prompts.append("Повербанк  ·  наушники заряжены")
	elif near_door and _can_toggle_doors():
		prompts.append("E  —  toggle the doors")
	if _player.is_seated():
		if algorithm_scenarios.can_offer_seat(_occupied_seat) or Dialogue.can_offer_elder_seat(_occupied_seat):
			prompts.append("F  —  уступить место")
		else:
			prompts.append("F  —  stand up")
	elif _player.can_sit() and not _nearest_seat().is_empty():
		prompts.append("F  —  sit down")
	prompt_label.visible = not prompts.is_empty()
	prompt_label.text = "      ".join(prompts)

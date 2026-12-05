extends Node

## Верхняя «предупреждающая» разметка и плашка «ГИД» на кромке панели.
class PanelDecor extends Control:
    var accent := Color.WHITE
    var stripe_height := 7.0
    ## The decor is laid out inside the panel content rect, so it draws back
    ## towards the real panel edges by this offset.
    var origin := Vector2.ZERO
    var padding_h := 22.0
    var badge_rect := Rect2(16.0, 0.0, 52.0, 22.0)
    var badge_text := "ГИД"
    var badge_font: Font
    var badge_style: StyleBox

    func _draw() -> void:
        # The band hugs the outer top edge and stops before the rounded corners.
        var left := origin.x + 14.0
        var right := origin.x + size.x + padding_h * 2.0 - 14.0
        var top := origin.y
        draw_rect(Rect2(left, top, right - left, stripe_height), Color(0.03, 0.025, 0.01, 0.92))
        # Косые янтарные штрихи на чёрной ленте — разметка у края платформы.
        var slant := stripe_height
        var x := left - slant
        while x < right:
            draw_colored_polygon(PackedVector2Array([
                Vector2(x, top + stripe_height),
                Vector2(x + slant, top + stripe_height),
                Vector2(x + slant * 2.0, top),
                Vector2(x + slant, top),
            ]), accent)
            x += 16.0
        if badge_style == null or badge_font == null:
            return
        var rect := Rect2(badge_rect.position + origin, badge_rect.size)
        draw_style_box(badge_style, rect)
        var font_size := 11
        var text_width := badge_font.get_string_size(
            badge_text, HORIZONTAL_ALIGNMENT_LEFT, -1.0, font_size).x
        var baseline := rect.position.y \
            + (rect.size.y - badge_font.get_height(font_size)) * 0.5 \
            + badge_font.get_ascent(font_size)
        draw_string(badge_font,
            Vector2(rect.position.x + (rect.size.x - text_width) * 0.5, baseline),
            badge_text, HORIZONTAL_ALIGNMENT_LEFT, -1.0, font_size, Color("1a1400"))


const FLAGS := "user://tutorial.cfg"

# --- палитра: жёлто-чёрная разметка --------------------------------------
## Фон панели: тёплый почти чёрный, платформа и поезд слегка просвечивают.
const COLOR_PANEL_BG := Color(0.05, 0.045, 0.02, 0.84)
## Янтарный акцент: рамка, полоса, прогресс, основная кнопка.
const COLOR_ACCENT := Color("f2b705")
const COLOR_BORDER := Color(0.949, 0.718, 0.02, 0.7)
const COLOR_GLOW := Color(0.949, 0.718, 0.02, 0.22)
const COLOR_TITLE := Color("ffc933")
const COLOR_BODY := Color("f4ead0")
## Приглушённый золотой для мелких подписей.
const COLOR_LABEL := Color("c9a227")
const COLOR_BUTTON_TEXT := Color("1a1400")
const COLOR_BAR_BG := Color(0.16, 0.12, 0.05, 1.0)

# --- печать текста -------------------------------------------------------
const TYPE_SPEED_BODY := 45.0
const TYPE_SPEED_TITLE := 60.0
const PAUSE_SENTENCE := 0.25
const PAUSE_COMMA := 0.10
const PAUSE_DASH := 0.08
const PAUSE_ELLIPSIS := 0.30
## Сколько ждать после окончания печати, прежде чем шаг закроется сам.
const AUTO_ADVANCE_DELAY := 0.7

# --- панель --------------------------------------------------------------
const PANEL_MAX_WIDTH := 1000.0
const PANEL_SIDE_MARGIN := 28.0
const PANEL_BOTTOM_MARGIN := 26.0
const PANEL_MAX_HEIGHT_RATIO := 0.28
const PANEL_SEPARATION := 6.0
const PANEL_PADDING_H := 22.0
const PANEL_PADDING_V := 14.0
## Сверху остаётся место под разметку и плашку «ГИД».
const PANEL_PADDING_TOP := 32.0
const PANEL_STRIPE_WIDTH := 3.0
const PANEL_INNER_SEPARATION := 14.0
const PANEL_INTRO_TIME := 0.5
const PANEL_OUTRO_TIME := 0.32
const PANEL_BUTTON_HEIGHT := 34.0
## Компактные отступы включаются только на низких окнах, когда обычная
## раскладка не влезает в PANEL_MAX_HEIGHT_RATIO: текст должен читаться
## целиком, например на 1024x600.
const COMPACT_PADDING_TOP := 26.0
const COMPACT_PADDING_V := 9.0
const COMPACT_SEPARATION := 3.0
const COMPACT_BAR_HEIGHT := 3.0
const COMPACT_LINE_SPACING := 2
const PANEL_WARNING_HEIGHT := 7.0
const PANEL_BADGE_X := 16.0
const PANEL_BADGE_WIDTH := 52.0
const PANEL_BADGE_HEIGHT := 22.0
## Место под индикатор речи в правом верхнем углу панели.
const SPEECH_SIZE := Vector2(26, 16)

const STEP_TEXTS := [
    ["Добро пожаловать в Last Station", "Смотри, здесь всё просто. Нас ждут две станции, посадка и выход. В вагоне и на платформе пока никого нет, так что можно спокойно осмотреться. Пропустить обучение можно в любой момент.", "Начать"],
    ["Осмотрись на платформе", "Платформа пустая — самое время размяться. W A S D или стрелки двигают героя. Сделай пару шагов вдоль платформы, и пойдём дальше.", ""],
    ["Попробуй ускориться", "Теперь попробуй ускориться: удерживай Shift во время движения. В основной игре это помогает проскочить к двери, пока они открыты.", ""],
    ["Наушники и нервы", "Нажми Q, чтобы снять наушники, и ещё раз, чтобы надеть. Нервы и наушники — главное, за чем нужно следить в поездке. Здесь можно потренироваться без спешки.", ""],
    ["Зайди в вагон", "Вот и поезд. Двери откроются сами — подойди к проёму и войди в вагон. В обучении состав будет ждать тебя сколько нужно.", ""],
    ["Устройся в вагоне", "F рядом со свободным сиденьем — сесть или встать. E открывает и закрывает двери. Держись подальше от шумных пассажиров и береги нервы.", "Поехали"],
    ["Едем на следующую станцию", "Двери закрылись, и поезд тронулся. Смотри, как платформа уплывает назад. Выходить можно только после остановки, когда двери откроются.", ""],
    ["Выходи на платформу", "Вот и вторая станция. Если сидишь, встань клавишей F и выйди через открытую дверь на платформу.", ""],
    ["Первая поездка завершена", "Первая поездка позади: ты освоил движение, наушники, посадку и выход. Дальше — главное меню и своя собственная поездка.", "В главное меню"],
]

var game: Node
var ride: CrowdRideController
var student: StudentActor
var step := 0
var origin := Vector3.ZERO
var distance := 0.0
var leaving := false

# UI
var panel: PanelContainer
var progress: Label
var title: Label
var body: Label
var bar: ProgressBar
var next: Button
var hint: Label
var _speech: Control
var _decor: PanelDecor
var _stripe: ColorRect
var _panel_style: StyleBoxFlat
var _bar_fill: StyleBoxFlat
var _eq_bars: Array[ColorRect] = []
var _eq_time := 0.0
var _glow_time := 0.0
var _box: VBoxContainer
var _skip: Button
var _compact := false
var _compact_applied := false
var _pad_top := PANEL_PADDING_TOP
var _pad_bottom := PANEL_PADDING_V
var _sep := PANEL_SEPARATION
var _bar_height := 4.0
var _line_spacing := 4
var _panel_tween: Tween
var _next_tween: Tween

# Печать
var _typing := false
var _typing_finished := false
var _type_stage := 0
var _type_label: Label
var _type_text := ""
var _type_speed := TYPE_SPEED_BODY
var _type_shown := 0
var _type_accum := 0.0
var _body_text := ""
var _step_elapsed := 0.0
var _typing_done_elapsed := 0.0
var _blink_time := 0.0

# Автопереходы
var _auto_latched := false
var removed_headphones := false


func _ready() -> void:
    var cfg := ConfigFile.new()
    cfg.load(FLAGS)
    if cfg.get_value("tutorial", "finished", false):
        get_tree().change_scene_to_file.call_deferred("res://scenes/main.tscn")
        return
    SaveGame.tutorial_active = true
    SaveGame.from_pavilion = true
    SaveGame.resume_requested = false
    SettingsStore.load_settings()
    SettingsStore.apply_display()
    game = load("res://game.tscn").instantiate()
    # Configure before _ready starts the station timetable.
    ride = game.get_node("CrowdRide")
    ride.station_dwell_seconds = 86400.0
    ride.travel_seconds = 18.0
    ride.debug_controls = false
    game.get_node("CrowdSpawner").population_enabled = false
    game.get_node("AlgorithmScenarios").enabled = false
    add_child(game)
    # The lesson speaks for itself: hide the ride HUD and the crowd readouts.
    for hud_name in ["HUD", "CrowdHUD", "CrowdDebug"]:
        var hud := game.get_node_or_null(hud_name)
        if hud != null:
            hud.visible = false
    student = game.get_node("Student")
    origin = student.position
    game.crowd_spawner.external_damage_mult = 0.0
    game.set_process_unhandled_input(false)
    _build_ui()
    _show_step()
    _play_panel_intro()


# --- интерфейс -----------------------------------------------------------

func _build_ui() -> void:
    var layer := CanvasLayer.new()
    layer.layer = 30
    add_child(layer)
    var root := Control.new()
    root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    root.mouse_filter = Control.MOUSE_FILTER_IGNORE
    layer.add_child(root)

    panel = PanelContainer.new()
    panel.name = "TutorialPanel"
    panel.mouse_filter = Control.MOUSE_FILTER_STOP
    panel.clip_contents = true
    root.add_child(panel)
    panel.anchor_left = 0.5
    panel.anchor_right = 0.5
    panel.anchor_top = 1.0
    panel.anchor_bottom = 1.0
    panel.grow_horizontal = Control.GROW_DIRECTION_BOTH
    panel.grow_vertical = Control.GROW_DIRECTION_BEGIN
    panel.gui_input.connect(_on_panel_gui_input)

    _panel_style = StyleBoxFlat.new()
    _panel_style.bg_color = COLOR_PANEL_BG
    _panel_style.border_color = COLOR_BORDER
    _panel_style.set_border_width_all(2)
    _panel_style.set_corner_radius_all(14)
    _panel_style.shadow_color = COLOR_GLOW
    _panel_style.shadow_size = 16
    _panel_style.content_margin_left = PANEL_PADDING_H
    _panel_style.content_margin_right = PANEL_PADDING_H
    _panel_style.content_margin_top = PANEL_PADDING_TOP
    _panel_style.content_margin_bottom = PANEL_PADDING_V
    panel.add_theme_stylebox_override("panel", _panel_style)

    var row := HBoxContainer.new()
    row.add_theme_constant_override("separation", int(PANEL_INNER_SEPARATION))
    row.mouse_filter = Control.MOUSE_FILTER_IGNORE
    panel.add_child(row)

    _stripe = ColorRect.new()
    _stripe.color = COLOR_ACCENT
    _stripe.custom_minimum_size = Vector2(PANEL_STRIPE_WIDTH, 0)
    _stripe.size_flags_vertical = Control.SIZE_EXPAND_FILL
    _stripe.mouse_filter = Control.MOUSE_FILTER_IGNORE
    row.add_child(_stripe)

    var box := VBoxContainer.new()
    box.add_theme_constant_override("separation", int(PANEL_SEPARATION))
    box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    box.mouse_filter = Control.MOUSE_FILTER_IGNORE
    row.add_child(box)
    _box = box

    var heading := HBoxContainer.new()
    heading.add_theme_constant_override("separation", 12)
    heading.mouse_filter = Control.MOUSE_FILTER_IGNORE
    box.add_child(heading)
    title = Label.new()
    title.add_theme_font_size_override("font_size", 22)
    title.add_theme_color_override("font_color", COLOR_TITLE)
    title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    title.mouse_filter = Control.MOUSE_FILTER_IGNORE
    heading.add_child(title)
    progress = Label.new()
    progress.add_theme_color_override("font_color", COLOR_LABEL)
    progress.add_theme_font_size_override("font_size", 12)
    progress.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
    progress.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
    progress.mouse_filter = Control.MOUSE_FILTER_IGNORE
    heading.add_child(progress)
    _speech = Control.new()
    _speech.custom_minimum_size = SPEECH_SIZE
    _speech.mouse_filter = Control.MOUSE_FILTER_IGNORE
    heading.add_child(_speech)
    for index in 3:
        var eq_bar := ColorRect.new()
        eq_bar.color = COLOR_ACCENT
        eq_bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
        eq_bar.size = Vector2(3.0, 5.0)
        eq_bar.position = Vector2(2.0 + 7.0 * index, SPEECH_SIZE.y - 5.0)
        _speech.add_child(eq_bar)
        _eq_bars.append(eq_bar)
    hint = Label.new()
    hint.text = "▼"
    hint.add_theme_font_size_override("font_size", 14)
    hint.add_theme_color_override("font_color", COLOR_ACCENT)
    hint.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    hint.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
    hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
    hint.visible = false
    _speech.add_child(hint)

    bar = ProgressBar.new()
    bar.max_value = 9
    bar.step = 1
    bar.show_percentage = false
    bar.custom_minimum_size = Vector2(0, 4)
    bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
    var bar_bg := StyleBoxFlat.new()
    bar_bg.bg_color = COLOR_BAR_BG
    bar_bg.set_corner_radius_all(2)
    _bar_fill = StyleBoxFlat.new()
    _bar_fill.bg_color = COLOR_ACCENT
    _bar_fill.set_corner_radius_all(2)
    bar.add_theme_stylebox_override("background", bar_bg)
    bar.add_theme_stylebox_override("fill", _bar_fill)
    box.add_child(bar)

    body = Label.new()
    body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    body.clip_text = true
    body.size_flags_vertical = Control.SIZE_EXPAND_FILL
    body.add_theme_color_override("font_color", COLOR_BODY)
    body.add_theme_font_size_override("font_size", 18)
    body.add_theme_constant_override("line_spacing", 4)
    body.mouse_filter = Control.MOUSE_FILTER_IGNORE
    box.add_child(body)

    var buttons := HBoxContainer.new()
    buttons.add_theme_constant_override("separation", 12)
    buttons.mouse_filter = Control.MOUSE_FILTER_IGNORE
    box.add_child(buttons)
    next = Button.new()
    next.custom_minimum_size = Vector2(200, PANEL_BUTTON_HEIGHT)
    _style_button(next, true)
    next.pressed.connect(_advance)
    buttons.add_child(next)
    var spacer := Control.new()
    spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    spacer.mouse_filter = Control.MOUSE_FILTER_IGNORE
    buttons.add_child(spacer)
    var skip := Button.new()
    skip.text = "Пропустить обучение"
    skip.custom_minimum_size.y = PANEL_BUTTON_HEIGHT
    _style_button(skip, false)
    skip.pressed.connect(_finish)
    buttons.add_child(skip)
    _skip = skip

    # Разметка и плашка рисуются поверх содержимого панели.
    var badge_font := FontVariation.new()
    badge_font.base_font = title.get_theme_font("font")
    badge_font.variation_embolden = 0.7
    var badge_style := StyleBoxFlat.new()
    badge_style.bg_color = COLOR_ACCENT
    badge_style.set_corner_radius_all(6)
    _decor = PanelDecor.new()
    _decor.mouse_filter = Control.MOUSE_FILTER_IGNORE
    _decor.accent = COLOR_ACCENT
    _decor.origin = Vector2(-PANEL_PADDING_H, -PANEL_PADDING_TOP)
    _decor.padding_h = PANEL_PADDING_H
    _decor.stripe_height = PANEL_WARNING_HEIGHT
    _decor.badge_rect = Rect2(PANEL_BADGE_X, 0.0, PANEL_BADGE_WIDTH, PANEL_BADGE_HEIGHT)
    _decor.badge_style = badge_style
    _decor.badge_font = badge_font
    panel.add_child(_decor)

    if not get_viewport().size_changed.is_connected(_on_viewport_resized):
        get_viewport().size_changed.connect(_on_viewport_resized)


func _style_button(button: Button, primary: bool) -> void:
    button.focus_mode = Control.FOCUS_ALL
    button.add_theme_font_size_override("font_size", 15)
    var normal := StyleBoxFlat.new()
    normal.set_border_width_all(1)
    normal.set_corner_radius_all(8)
    normal.content_margin_left = 18
    normal.content_margin_right = 18
    normal.content_margin_top = 6
    normal.content_margin_bottom = 6
    var hover := normal.duplicate() as StyleBoxFlat
    var pressed := normal.duplicate() as StyleBoxFlat
    var focus := normal.duplicate() as StyleBoxFlat
    focus.set_border_width_all(2)
    if primary:
        normal.bg_color = COLOR_ACCENT
        normal.border_color = COLOR_ACCENT.lightened(0.18)
        hover.bg_color = COLOR_ACCENT.lightened(0.22)
        hover.border_color = COLOR_ACCENT.lightened(0.35)
        pressed.bg_color = COLOR_ACCENT.darkened(0.22)
        pressed.border_color = COLOR_ACCENT.darkened(0.10)
        focus.bg_color = COLOR_ACCENT.lightened(0.12)
        focus.border_color = Color(1.0, 0.96, 0.78)
        button.add_theme_color_override("font_color", COLOR_BUTTON_TEXT)
        button.add_theme_color_override("font_hover_color", COLOR_BUTTON_TEXT)
        button.add_theme_color_override("font_pressed_color", COLOR_BUTTON_TEXT)
        button.add_theme_color_override("font_focus_color", COLOR_BUTTON_TEXT)
    else:
        normal.bg_color = Color(0.07, 0.06, 0.03, 0.75)
        normal.border_color = COLOR_BORDER
        hover.bg_color = Color(0.12, 0.10, 0.05, 0.85)
        hover.border_color = COLOR_ACCENT
        pressed.bg_color = Color(0.05, 0.045, 0.02, 0.9)
        pressed.border_color = COLOR_ACCENT.darkened(0.20)
        focus.bg_color = hover.bg_color
        focus.border_color = COLOR_TITLE
        button.add_theme_color_override("font_color", COLOR_BODY)
        button.add_theme_color_override("font_hover_color", COLOR_TITLE)
        button.add_theme_color_override("font_pressed_color", COLOR_BODY)
        button.add_theme_color_override("font_focus_color", COLOR_TITLE)
    button.add_theme_stylebox_override("normal", normal)
    button.add_theme_stylebox_override("hover", hover)
    button.add_theme_stylebox_override("pressed", pressed)
    button.add_theme_stylebox_override("focus", focus)
    button.add_theme_stylebox_override("disabled", normal)


func _on_viewport_resized() -> void:
    _layout_panel(true)


func _layout_panel(from_resize := false) -> void:
    if panel == null or leaving:
        return
    var view := get_viewport().get_visible_rect().size
    if view.x < 2.0 or view.y < 2.0:
        return
    var width := minf(PANEL_MAX_WIDTH, view.x - PANEL_SIDE_MARGIN * 2.0)
    width = maxf(width, 260.0)
    var cap := view.y * PANEL_MAX_HEIGHT_RATIO
    # Room for the text first; squeeze the spacing only when the roomy layout
    # would push the body past the height cap and cut it off.
    _set_compact(false)
    var height := _measure_panel_height(width)
    if height > cap:
        _set_compact(true)
        height = _measure_panel_height(width)
    height = minf(height, cap)
    panel.offset_left = -width * 0.5
    panel.offset_right = width * 0.5
    panel.offset_bottom = -PANEL_BOTTOM_MARGIN
    panel.offset_top = -PANEL_BOTTOM_MARGIN - height
    # The window often resizes once right after the scene loads. Restarting the
    # intro keeps the panel sliding instead of snapping into its final spot,
    # while still using the fresh layout.
    if from_resize and _panel_tween != null and _panel_tween.is_valid() and _panel_tween.is_running():
        _play_panel_intro()


func _set_compact(compact: bool) -> void:
    if _compact_applied and _compact == compact:
        return
    _compact = compact
    _compact_applied = true
    _pad_top = COMPACT_PADDING_TOP if compact else PANEL_PADDING_TOP
    _pad_bottom = COMPACT_PADDING_V if compact else PANEL_PADDING_V
    _sep = COMPACT_SEPARATION if compact else PANEL_SEPARATION
    _bar_height = COMPACT_BAR_HEIGHT if compact else 4.0
    _line_spacing = COMPACT_LINE_SPACING if compact else 4
    if _panel_style != null:
        _panel_style.content_margin_top = _pad_top
        _panel_style.content_margin_bottom = _pad_bottom
    if _box != null:
        _box.add_theme_constant_override("separation", int(_sep))
    if body != null:
        body.add_theme_constant_override("line_spacing", _line_spacing)
    if bar != null:
        bar.custom_minimum_size.y = _bar_height
    if next != null:
        next.custom_minimum_size.y = PANEL_BUTTON_HEIGHT
    if _skip != null:
        _skip.custom_minimum_size.y = PANEL_BUTTON_HEIGHT


## Высота считается по полному тексту, поэтому во время печати панель не прыгает.
func _measure_panel_height(width: float) -> float:
    var body_font := body.get_theme_font("font")
    var body_size := body.get_theme_font_size("font_size")
    var body_width := width - PANEL_PADDING_H * 2.0 - PANEL_STRIPE_WIDTH - PANEL_INNER_SEPARATION
    body_width = maxf(body_width, 120.0)
    var text_size := body_font.get_multiline_string_size(
        body.text, HORIZONTAL_ALIGNMENT_LEFT, body_width, body_size)
    var line_height := body_font.get_height(body_size)
    var line_spacing := float(body.get_theme_constant("line_spacing"))
    var line_count := maxi(1, roundi(text_size.y / maxf(line_height, 1.0)))
    # get_multiline_string_size counts only the glyph rows; the Label also puts
    # line_spacing between them, and the last row must fit without clipping.
    var body_height := maxf(text_size.y + line_spacing * float(line_count - 1) + 1.0, line_height)
    var title_font := title.get_theme_font("font")
    var title_height := title_font.get_height(title.get_theme_font_size("font_size"))
    var progress_font := progress.get_theme_font("font")
    var progress_height := progress_font.get_height(progress.get_theme_font_size("font_size"))
    var heading_height := maxf(maxf(title_height, progress_height), SPEECH_SIZE.y)
    # Buttons cannot go below font height plus style padding, so measure that
    # instead of trusting custom_minimum_size alone.
    var button_height := next.get_theme_font("font").get_height(
        next.get_theme_font_size("font_size")) + 12.0
    button_height = maxf(button_height, next.custom_minimum_size.y)
    return _pad_top + _pad_bottom + heading_height + _sep + _bar_height + _sep \
        + body_height + _sep + button_height


func _play_panel_intro() -> void:
    _layout_panel()
    var target := panel.position
    panel.position = target + Vector2(0.0, panel.size.y + 48.0)
    panel.modulate.a = 0.0
    if _panel_tween != null and _panel_tween.is_valid():
        _panel_tween.kill()
    _panel_tween = create_tween().set_parallel(true)
    _panel_tween.tween_property(panel, "position", target, PANEL_INTRO_TIME) \
        .set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
    _panel_tween.tween_property(panel, "modulate:a", 1.0, PANEL_INTRO_TIME)


# --- индикатор речи и свечение ------------------------------------------

func _pulse_glow(delta: float) -> void:
    if _panel_style == null:
        return
    _glow_time += delta
    _panel_style.shadow_color = Color(COLOR_GLOW.r, COLOR_GLOW.g, COLOR_GLOW.b,
        0.17 + 0.07 * (0.5 + 0.5 * sin(_glow_time * 2.1)))


func _animate_speech(delta: float) -> void:
    _eq_time += delta
    for index in _eq_bars.size():
        var bar_node: ColorRect = _eq_bars[index]
        var bar_height := 4.0 + 11.0 * (0.5 + 0.5 * sin(
            _eq_time * (7.0 + 1.9 * float(index)) + 2.3 * float(index)))
        bar_node.size = Vector2(3.0, bar_height)
        bar_node.position.y = SPEECH_SIZE.y - bar_height


## Пока гид говорит — прыгающие столбики, после — мигающий «▼».
func _set_speaking(speaking: bool) -> void:
    for bar_node in _eq_bars:
        bar_node.visible = speaking
    hint.visible = not speaking
    hint.modulate.a = 1.0


# --- шаги ----------------------------------------------------------------

func _show_step() -> void:
    _stop_typing()
    _kin_tween(_next_tween)
    _next_tween = null
    _auto_latched = false
    removed_headphones = false
    progress.text = "УЧЕБНАЯ ПОЕЗДКА  ·  ШАГ %d ИЗ 9" % (step + 1)
    bar.value = step + 1
    next.text = STEP_TEXTS[step][2]
    next.visible = not next.text.is_empty()
    next.modulate.a = 0.0
    _set_speaking(true)
    title.text = STEP_TEXTS[step][0]
    body.text = STEP_TEXTS[step][1]
    body.visible_characters = 0
    title.visible_characters = 0
    _body_text = STEP_TEXTS[step][1]
    _step_elapsed = 0.0
    _typing_done_elapsed = 0.0
    _blink_time = 0.0
    _type_stage = 0
    _type_label = title
    _type_text = title.text
    _type_speed = TYPE_SPEED_TITLE
    _type_shown = 0
    _type_accum = 0.0
    _typing = true
    _typing_finished = false
    origin = student.position
    distance = 0.0
    _layout_panel()


func _advance() -> void:
    if leaving or _typing:
        return
    if step == 8:
        _finish()
        return
    if step == 5:
        if not game.is_player_inside_train():
            _show_notice("Сначала вернись в вагон через открытую дверь.")
            return
        if ride._state != CrowdRideController.RideState.STOP:
            return
        ride.advance_to_next_station()
    step += 1
    _show_step()


func _show_notice(message: String) -> void:
    body.text = message
    body.visible_characters = -1
    _typing = false
    _typing_finished = true
    _typing_done_elapsed = _step_elapsed
    _set_speaking(false)
    _layout_panel()


# --- печать --------------------------------------------------------------

func _tick_typing(delta: float) -> void:
    if not _typing or _type_label == null:
        return
    var length := _type_text.length()
    if length == 0:
        _finish_type_stage()
        return
    _type_accum += delta * _type_speed
    var target := mini(int(floor(_type_accum)), length)
    while _type_shown < target:
        var character := _type_text[_type_shown]
        _type_shown += 1
        # The pause is taken out of the character budget, so the next glyph
        # waits the full punctuation delay no matter the frame rate.
        _type_accum -= _pause_for(character) * _type_speed
    _type_label.visible_characters = _type_shown
    if _type_shown >= length:
        _finish_type_stage()


func _pause_for(character: String) -> float:
    match character:
        ".", "!", "?":
            return PAUSE_SENTENCE
        ",", ";", ":":
            return PAUSE_COMMA
        "—", "–":
            return PAUSE_DASH
        "…":
            return PAUSE_ELLIPSIS
    return 0.0


func _finish_type_stage() -> void:
    if not _typing:
        return
    if _type_stage == 0:
        title.visible_characters = -1
        _type_stage = 1
        _type_label = body
        _type_text = _body_text
        _type_speed = TYPE_SPEED_BODY
        _type_shown = 0
        _type_accum = 0.0
        return
    body.visible_characters = -1
    _typing = false
    _on_typing_finished()


func _on_typing_finished() -> void:
    _typing_finished = true
    _typing_done_elapsed = _step_elapsed
    _set_speaking(false)
    if next.visible:
        next.modulate.a = 0.0
        _kin_tween(_next_tween)
        _next_tween = create_tween()
        _next_tween.tween_property(next, "modulate:a", 1.0, 0.3) \
            .set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)


func _complete_typing() -> void:
    if not _typing:
        return
    title.visible_characters = -1
    body.visible_characters = -1
    _typing = false
    _on_typing_finished()


func _stop_typing() -> void:
    _typing = false
    _typing_finished = false
    _type_label = null
    _type_text = ""
    _type_shown = 0
    _type_accum = 0.0


# --- ввод ----------------------------------------------------------------

func _input(event: InputEvent) -> void:
    if leaving:
        return
    if event.is_action_pressed("ui_cancel"):
        _finish()
        get_viewport().set_input_as_handled()
        return
    if event is InputEventKey and event.pressed and not event.echo:
        var key_event := event as InputEventKey
        var key := key_event.keycode
        if key == KEY_ENTER or key == KEY_KP_ENTER or key == KEY_SPACE:
            if _handle_confirm():
                get_viewport().set_input_as_handled()


## Возвращает true, если нажатие что-то сделало.
func _handle_confirm() -> bool:
    if leaving:
        return false
    if _typing:
        _complete_typing()
        return true
    if _typing_finished and next.visible:
        _advance()
        return true
    return false


func _on_panel_gui_input(event: InputEvent) -> void:
    if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
        if _handle_confirm():
            panel.accept_event()


func _unhandled_input(event: InputEvent) -> void:
    # Keep the real interaction controls while preventing restart/menu from bypassing the lesson.
    if event.is_action_pressed("interact") or event.is_action_pressed("sit") or event.is_action_pressed("emote"):
        game._unhandled_input(event)


# --- ход обучения --------------------------------------------------------

func _process(delta: float) -> void:
    if student == null or leaving:
        return
    _step_elapsed += delta
    var moved := student.position.distance_to(origin)
    origin = student.position
    distance += moved
    _tick_typing(delta)
    _track_progress(moved)
    _pulse_glow(delta)
    if _typing:
        _animate_speech(delta)
    if _typing_finished:
        _blink_time += delta
        hint.modulate.a = 0.55 + 0.45 * (0.5 + 0.5 * sin(_blink_time * 3.2))
    _maybe_advance()


func _track_progress(moved: float) -> void:
    match step:
        1:
            if distance > 2.0:
                _auto_latched = true
        2:
            if moved > 0.01 and Input.is_action_pressed("sprint"):
                _auto_latched = true
        3:
            if student.has_headphones_off():
                removed_headphones = true
            elif removed_headphones:
                _auto_latched = true
        4:
            if game.is_player_inside_train() and ride._state == CrowdRideController.RideState.STOP:
                _auto_latched = true
        6:
            if ride._level >= 1 and ride._state == CrowdRideController.RideState.STOP:
                _auto_latched = true
        7:
            if not game.is_player_inside_train() and not game._arrival_in_progress:
                _auto_latched = true


func _maybe_advance() -> void:
    if not _typing_finished or not _auto_latched:
        return
    if _step_elapsed - _typing_done_elapsed < AUTO_ADVANCE_DELAY:
        return
    _auto_latched = false
    _advance()


# --- завершение ----------------------------------------------------------

func _finish() -> void:
    if leaving:
        return
    var cfg := ConfigFile.new()
    cfg.load(FLAGS)
    cfg.set_value("tutorial", "finished", true)
    var error := cfg.save(FLAGS)
    if error != OK:
        body.text = "Не удалось сохранить обучение. Проверьте доступ к папке сохранений и попробуйте ещё раз."
        body.visible_characters = -1
        return
    leaving = true
    _stop_typing()
    for bar_node in _eq_bars:
        bar_node.visible = false
    hint.visible = false
    _kin_tween(_next_tween)
    _kin_tween(_panel_tween)
    _panel_tween = create_tween().set_parallel(true)
    _panel_tween.tween_property(panel, "position",
        panel.position + Vector2(0.0, panel.size.y + 64.0), PANEL_OUTRO_TIME) \
        .set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
    _panel_tween.tween_property(panel, "modulate:a", 0.0, PANEL_OUTRO_TIME)
    _panel_tween.chain().tween_callback(_leave_to_main)


func _leave_to_main() -> void:
    get_tree().change_scene_to_file("res://scenes/main.tscn")


func _kin_tween(tween: Tween) -> void:
    if tween != null and tween.is_valid():
        tween.kill()


func _exit_tree() -> void:
    _stop_typing()
    _kin_tween(_panel_tween)
    _kin_tween(_next_tween)

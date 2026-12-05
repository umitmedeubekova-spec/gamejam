# Metro NPC Generator

Подключаемый ассет для **Godot Engine 4.x** (проверен на **Godot 4.3 stable**, рендерер
**GL Compatibility**). Он перекрашивает **существующих** пиксельных персонажей из
`res://assets/characters/` в реальном времени, не изменяя оригинальные PNG, и умеет
показывать тысячи NPC через `MultiMeshInstance2D` и компактные массивы данных.

- Стартовая сцена сразу спавнит **5 000 уникальных персонажей** по всем шести моделям.
- 4 000 уникальных вариантов одной модели в стандартном режиме: **10 оттенков кожи ×
  20 цветов верха × 20 цветов низа**.
- До **170 000** вариантов одной модели в расширенном режиме: **17 × 100 × 100**.
- Три режима отображения: **Individual**, **Crowd**, **Population**.
- Детерминированный Seed, восстановление внешности по ID, JSON и бинарное сохранение.
- Спавн по прямоугольнику, полигону, `NavigationRegion2D`, `TileMapLayer` и `Marker2D`
  с проверкой препятствий и минимальной дистанции.
- EditorPlugin с доком «Metro NPC Generator» и готовая демо-сцена.

> Оригинальные спрайты, сцены, `SpriteFrames`, палитры и скрипты не изменяются.
> Маски, LUT-палитра и материалы — отдельные ресурсы; на каждого NPC не создаётся
> ни одной новой текстуры.

---

## 1. Быстрый запуск

```bash
# из корня проекта (Windows, Godot 4.3)
godot --path .
```

### 1.1. Стартовая сцена: 5 000 уникальных персонажей

Открывается `demo/showcase.tscn` и сразу, без нажатия кнопок:

- генерирует **ровно 5 000 уникальных персонажей** по всем шести моделям
  (`baby`, `schoolboy`, `student`, `crowd`, `babushka`, `couple`);
- перекрашивает у каждого **кожу, верхнюю и нижнюю одежду** (10 × 20 × 20 цветов);
- анимирует каждого: шейдер `crowd_batch` проигрывает **полный набор анимаций** модели
  (idle, walk, run, sit и уникальные действия) — все 128 клипов шести моделей;
- рисует толпу через `MultiMeshInstance2D`: один draw call на модель, без узлов на NPC;
- показывает HUD: количество, модели, палитры, клипы, FPS, draw calls, память.

Управление: **WASD / стрелки** или перетаскивание мышью — панорама, **колесо** — зум,
**C** — включить/выключить полный цикл анимаций, **R** — перегенерировать 5 000
персонажей с новым Seed. Стартовый зум 0,2 показывает почти всю карту 8 000 × 5 000;
приблизьте колесом, чтобы рассмотреть отдельные лица и одежду.

### 1.2. Демо-сцена инструментов

`demo/demo_world.tscn` остаётся отдельной сценой для ручной работы с генератором:

- тёмная карта метро с препятствиями;
- камера: **WASD / стрелки**, перетаскивание средней или левой кнопкой, **колесо** — зум;
- слева — генерация, палитры, Seed, размер карты, сохранение;
- справа — сравнение **ORIGINAL / GENERATED**, слайдеры кожи/верха/низа и постраничная
  галерея (6 персонажей на страницу);
- снизу — реальная статистика: FPS, frame time, generation time, variants, generated,
  active, rendered, duplicates, chunks, memory, draw calls, mode.

Кнопки демо: `Generate One`, `Generate 100`, `Generate 1 000`, `Generate 4 000`,
`Generate 170 000 Data`, `Spawn Population`, `Randomize Colors`, `Clear All`, `Save`,
`Load`; переключатель `Individual / Crowd / Population`.

Открыть демо-сцену: в редакторе `F6` для `demo/demo_world.tscn` или
`godot --path . res://demo/demo_world.tscn`.

`Generate 170 000 Data` создаёт только записи (без узлов). Чтобы увидеть их, нажмите
`Spawn Population` и режим `Population`: камера стримит только близкие чанки.

---

## 2. Установка в другой проект

1. Скопируйте папку `addons/metro_npc_generator/` целиком.
2. Скопируйте оригинальные ассеты, на которые ссылаются конфиги:
   `assets/characters/{baby,schoolboy,student,crowd,babushka,couple}` — **вместе с
   `.tscn`, `.tres`, `.png` и `.import`**. Пути в конфигах начинаются с
   `res://assets/characters/...`, поэтому сохраняйте эту структуру.
3. `Project → Project Settings → Plugins` → включите **Metro NPC Generator**.
4. Откройте док **Metro NPC Generator** (панель справа/слева в редакторе).
5. В настройках проекта включите фильтрацию текстур **Nearest** (в демо это уже сделано:
   `rendering/textures/canvas_textures/default_texture_filter = 0`).

Плагин регистрирует шесть моделей автоматически, если папки лежат на своих местах.
Маски уже собраны и импортированы как lossless, без mipmap и без VRAM-сжатия. Если
Godot переимпортирует их, проверьте эти параметры в `.import` (они приложены).

Редакторская логика (`plugin.gd`, `ui/generator_dock.gd`) отделена от runtime:
ядро в `core/`, оптимизация в `optimization/`, шейдеры в `shaders/`.

---

## 3. Структура

```text
res://
├── assets/characters/…              # ОРИГИНАЛЬНЫЕ ассеты (не изменяются)
├── addons/metro_npc_generator/
│   ├── plugin.cfg / plugin.gd       # EditorPlugin + док
│   ├── core/
│   │   ├── palette_set.gd           # 17 / 100 / 100 согласованных цветов
│   │   ├── palette_manager.gd       # общая LUT-текстура 128×3
│   │   ├── character_config.gd      # конфиг модели (.tres)
│   │   ├── character_registry.gd    # поиск сцен, атласов, анимаций, масок
│   │   ├── npc_data.gd              # одна запись внешности
│   │   ├── population_store.gd      # компактные массивы + JSON/бинарный формат
│   │   ├── npc_generator.gd         # варианты, ID, Seed, 4 000 / 170 000
│   │   ├── character_2d.gd          # обёртка оригинальной сцены + шейдер
│   │   ├── npc_manager.gd           # режимы, статистика, save/load
│   │   ├── npc_spawner.gd           # зоны, препятствия, дистанция, Seed
│   │   └── spawn_settings.gd        # ресурс настроек спавна
│   ├── shaders/
│   │   ├── palette_swap.gdshader    # индивидуальный персонаж
│   │   ├── crowd_batch.gdshader     # MultiMesh + кадр из TIME
│   │   └── character_mask.gdshader  # просмотр маски в доке
│   ├── masks/*.png                  # R=кожа, G=верх, B=низ
│   ├── optimization/
│   │   ├── object_pool.gd           # пул Character2D для Individual
│   │   ├── chunk_manager.gd         # пространственные чанки
│   │   └── crowd_renderer.gd        # батчи MultiMesh по модели
│   ├── resources/
│   │   ├── character_configs/*.tres
│   │   ├── palettes/metro_default.tres
│   │   └── spawn_settings.tres
│   ├── tools/build_character_masks.py
│   └── ui/generator_dock.{tscn,gd}
├── demo/
│   ├── showcase.{tscn,gd}           # СТАРТ: 5 000 уникальных персонажей
│   └── demo_world.tscn, …           # карта, камера, UI, контроллер
├── tests/…                          # 7 автоматических проверок
├── project.godot
└── README_RU.md
```

---

## 4. Как это работает

### 4.1. Маски

`tools/build_character_masks.py` анализирует палитры исходников (`*/src/*.py`,
`babushka/palette.gpl`) и раскрашивает пиксели атласа в точные цвета:

- **R** — кожа (лицо, руки, шея);
- **G** — верхняя одежда;
- **B** — нижняя одежда;
- **чёрный** — всё остальное: контуры, глаза, волосы, обувь, аксессуары, прозрачность.

Одинаковые цвета, встречающиеся в разных элементах, разделяются правилами по Y внутри
кадра (например, `#715056` — воротник и брюки в `crowd`; синие джинсы в `couple`).
Скрипт не трогает оригинальные PNG и пишет только `masks/<model>_mask.png`.

```bash
python addons/metro_npc_generator/tools/build_character_masks.py --check
python addons/metro_npc_generator/tools/build_character_masks.py            # пересобрать
python addons/metro_npc_generator/tools/build_character_masks.py --preview /tmp/mask_qa
```

Нужен Python 3.10+ и Pillow (`python -m pip install Pillow`). Готовые маски уже лежат
в репозитории.

Пиксели в масках (суммарно по атласу 512×512):

| Модель | Кожа (R) | Верх (G) | Низ (B) |
|---|---:|---:|---:|
| baby | 3 343 | 7 938 | 913 |
| schoolboy | 5 628 | 14 718 | 4 656 |
| student | 8 172 | 34 346 | 6 658 |
| crowd | 3 159 | 20 477 | 3 088 |
| babushka | 7 390 | 42 761 | 15 319 |
| couple | 8 571 | 36 852 | 10 148 |

### 4.2. Перекраска без потери объёма

Оба шейдера используют одну формулу:

```glsl
ratio = clamp(luma(source) / luma(base_color), 0.12, 1.9);
recoloured = target_color * ratio;
result = mix(source.rgb, recoloured, mask_channel);
```

- тёмные пиксели остаются тёмными, светлые — светлыми: тени, блики и «пиксельный» объём
  сохраняются, область не заливается плоским цветом;
- `mask` выбирает область; чёрные пиксели копируются один в один, включая альфу;
- базовая палитра модели задана в `.tres` (`skin_base`, `upper_base`, `lower_base`);
- LUT-палитра — одна текстура `128×3` на весь проект, поэтому цвет ищется одной
  выборкой, без тяжёлых вычислений на пиксель;
- `AtlasTexture` кадра уже даёт UV в пространстве атласа, поэтому маска читается по тем
  же координатам (флаг `mask_is_region_space` оставлен для нестандартного арта).

### 4.3. Полный набор анимаций в Crowd

Обычный Crowd-режим показывает каждому NPC один клип. Для стартовой сцены включён
`cycle_animations`: `MetroCrowdRenderer` собирает **animation LUT** — текстуру 64 × 1,
где каждый texel хранит `row`, `col`, `frames` и `fps` одного клипа модели. Шейдер
выбирает клип по `TIME`, проигрывает его от первого кадра до последнего и переходит к
следующему. Фаза берётся из Seed NPC, поэтому 5 000 персонажей не переключаются
синхронно. Порядок клипов: `idle_*`, `walk_*`, `run_*`, `sit_*`, затем остальные.

Переключение в рантайме:

```gdscript
manager.set_cycle_animations(true)   # полный набор для каждого NPC
manager.set_cycle_animations(false)  # один клип на NPC (как раньше)
```

Клип должен занимать последовательные ячейки одного ряда атласа — все 128 клипов
исходных ассетов этому соответствуют.

### 4.4. Crowd: кадр анимации на GPU

`MetroCrowdRenderer` создаёт **один `MultiMesh` на модель** (один draw call на модель).
В `COLOR` передаются индексы палитр (skin/upper/lower), в `INSTANCE_CUSTOM` — строка
атласа, число кадров, фаза и FPS. Шейдер выбирает кадр из `TIME`, поэтому 4 000
пассажиров анимируются без единого `AnimatedSprite2D` и без обновления из GDScript.
UV каждого экземпляра вычисляются из кадра и строки атласа.

### 4.5. Population: 170 000 без 170 000 узлов

`MetroPopulation` хранит только `PackedInt32Array` / `PackedByteArray` /
`PackedFloat32Array`: модель, индексы палитр, вариант, позицию, анимацию, направление,
Seed. `MetroChunkManager` делит карту на чанки; `MetroNpcManager` раз в 0,2 с отдаёт
`CrowdRenderer` только индексы видимых чанков (с ограничением `max_rendered_npcs`).
170 000 записей занимают единицы мегабайт и не создают ни одного узла.

Позиции для популяций **> 20 000** раскладываются «relaxed spacing»: без полного
соблюдения `min_distance`, иначе поиск позиций стал бы узким местом. Это явно
предупреждается в консоли.

---

## 5. API

### 5.1. Генератор (без узлов и сцены)

```gdscript
var generator := MetroNpcGenerator.new()
generator.ensure_ready()
generator.set_seed(12345)

# Один случайный NPC (модель можно не указывать).
var npc_data := generator.generate_random(&"crowd")

# До 4 000 уникальных вариантов; порядок — Seed-перестановка.
var variants := generator.generate_unique(&"student", 4000)

# Восстановление по числовому ID.
var restored := generator.get_variant_by_id(&"crowd", 1234)

# Узел с оригинальной сценой и шейдером.
var npc := generator.instantiate_character(npc_data)
npc.position = Vector2(300, 500)
add_child(npc)

# Применить другую внешность к уже созданному узлу.
generator.apply_appearance(npc, restored)

print(generator.get_max_combinations(&"crowd"))   # 4000 (10/20/20)
generator.set_counts(17, 100, 100)
print(generator.get_max_combinations(&"crowd"))   # 170000
```

Формула ID (для трёх независимых областей):

```text
variant_id = skin_index * upper_count * lower_count
           + upper_index * lower_count
           + lower_index
```

Глобальная уникальность — по ключу `(model_id, skin, upper, lower)`.

Регистрация собственной модели:

```gdscript
var config := MetroCharacterConfig.new()
config.model_id = &"my_npc"
config.scene_path = "res://my_npc.tscn"
config.frames_path = "res://my_npc_frames.tres"
config.mask_path = "res://masks/my_npc_mask.png"
config.skin_base = Color("#CE9C75")
config.upper_base = Color("#C5AC87")
config.lower_base = Color("#57404A")
generator.registry.register_character(config)
```

### 5.2. Менеджер (сцена, режимы, сохранение)

```gdscript
var npcs := MetroNpcManager.new()
add_child(npcs)                       # создаёт CharacterLayer, Spawner, CrowdRenderer
npcs.configure(null)                  # null = MetroPaletteSet.make_default()

npcs.set_seed(12345)
npcs.generate(4000, &"crowd")         # данные + расстановка + визуал
npcs.set_mode(MetroNpcManager.Mode.CROWD)

npcs.save_population()                # user://metro_population.json
npcs.save_population("user://my.bin", true)
npcs.clear_population()
npcs.load_population("user://my.bin", true)

var stats := npcs.get_stats()         # fps, frame_time_ms, generation_time_ms, …
```

Публичные методы: `generate`, `generate_data`, `generate_one`, `spawn_population`,
`spawn_random`, `save_population`, `load_population`, `clear_population`, `set_mode`,
`set_cycle_animations`, `set_seed`, `set_counts`, `get_stats`, `refresh_streaming`.

### 5.3. Спавн

```gdscript
npcs.spawner.spawn_rect = Rect2(-2400, -1500, 4800, 3000)
npcs.spawner.min_distance = 14.0
npcs.spawner.max_attempts = 32
npcs.spawner.avoid_obstacles = true
npcs.spawner.obstacle_collision_mask = 1
npcs.spawner.exclusion_rects = [Rect2(-200, -200, 400, 400)]
npcs.spawn_population()
```

Дополнительные зоны:

- **Полигон**: `use_polygon = true`, `spawn_polygon = PackedVector2Array([...])`.
- **NavigationRegion2D**: `navigation_region_path = ^"../NavigationRegion2D"` — если задан,
  точка обязана быть внутри полигона навигации.
- **TileMapLayer**: `tilemap_layer_path = ^"../Ground"` и
  `tilemap_requires_painted_cell = true` — только клетки с тайлом.
- **Marker2D**: `marker_parent_path` — заданные точки используются первыми.

Проверяются: прямоугольник/полигон, исключения, минимальная дистанция (пространственная
сетка), физические препятствия (`intersect_point` по маске), навигация и тайлмап.
Seed фиксирован, поэтому расстановка воспроизводима. Направление, стартовая анимация и
фаза анимации выбираются детерминированно из Seed записи.

### 5.4. Сохранение

JSON (`user://metro_population.json`) хранит по каждому NPC:
`id`, `model_id`, `variant_id`, `skin_index`, `upper_index`, `lower_index`,
`position_x`, `position_y`, `animation`, `direction`, плюс Seed и служебные поля.
Бинарный формат (`user://metro_population.bin`, magic `MNPG`, версия 2) хранит те же
данные компактными массивами и подходит для 170 000 записей. Загрузка восстанавливает
внешность, позицию, анимацию и направление, а также занятые точки спавна.

---

## 6. Производительность (реальные замеры)

Замеры на машине разработки, Godot 4.3 stable, GL Compatibility, headless для логики:

| Сценарий | Время | Память |
|---|---:|---:|
| 4 000 crowd: генерация + позиции + MultiMesh | 122,8 мс | +5,0 МБ |
| 20 000 crowd: генерация + позиции + MultiMesh | 624,9 мс | 32,7 МБ |
| 170 000 записей (расширенный режим, только данные) | 511 мс | компактные массивы |
| Population-стриминг у камеры | 503 видимых из 4 000, 8 чанков | — |
| Individual | до 300 полноценных узлов (`max_active_npcs`) | — |

Это не «170 000 одновременно анимированных узлов». 170 000 — это записи и стриминг;
одновременно рисуется только видимое подмножество (чанки + `max_rendered_npcs`).
FPS и draw calls зависят от GPU; в headless draw calls равны 0.

---

## 7. Тесты

Все проверки запускаются из корня проекта. Подставьте свой путь к Godot 4.3.

```bash
GODOT=/path/to/Godot_v4.3-stable_win64_console.exe

$GODOT --headless --path . --script res://tests/test_generator.gd     # 165 проверок
$GODOT --headless --path . --script res://tests/test_masks.gd         # 121 проверка
$GODOT --headless --path . --script res://tests/test_uniqueness.gd    # 25 проверок
$GODOT --headless --path . --script res://tests/test_performance.gd   # 20 проверок
$GODOT --headless --path . --script res://tests/test_demo.gd          # 52 проверки
$GODOT --headless --path . --script res://tests/test_showcase.gd      # 38 проверок
```

GPU-проверка шейдеров (открывает окно на несколько секунд):

```bash
$GODOT --path . --rendering-driver opengl3 res://tests/test_render.tscn  # 10 проверок
```

Фактические результаты последнего прогона:

| Набор | Проверок | Провалов | Что покрывает |
|---|---:|---:|---|
| `test_generator` | 165 | 0 | 6 сцен, атласы, анимации, конфиги, ID, Seed, JSON/бинарь, 4 000 на модель |
| `test_masks` | 121 | 0 | размеры, каналы, отсутствие пересечений, прозрачность, импорт масок |
| `test_uniqueness` | 25 | 0 | 4 000 × 6 моделей и 170 000 записей, 0 дублей, битовая проверка |
| `test_performance` | 20 | 0 | спавн, препятствия, Individual 300, Crowd 4 000/20 000, стриминг |
| `test_demo` | 52 | 0 | все кнопки демо, 6 моделей, галерея, save/load, 3 режима, 170 000 data |
| `test_showcase` | 38 | 0 | стартовая сцена: 5 000 уникальных, 6 моделей, все палитры и клипы, 6 батчей |
| `test_render` | 10 | 0 | GPU: перекрашены только маски, 0 изменённых посторонних пикселей; MultiMesh и Individual совпадают (mean diff 0.0000) |

`test_render` дополнительно сохраняет PNG в `user://`:
`metro_render_original.png`, `metro_render_generated.png`, `metro_render_crowd.png`.

Во время `test_performance` ожидаемы предупреждения о тесной области спавна и о
«relaxed spacing» — это проверяемые сценарии, а не ошибки.

---

## 8. Ограничения

- **Couple** — один спрайт с двумя людьми. Верх (пальто) и низ перекрашиваются общими
  каналами; синие джинсы разделены Y-правилом на верх/низ, но полностью независимая
  внешность каждого человека невозможна без раздельных атласов. Пара не считается
  двумя отдельными NPC.
- **Baby** — одежда перекрашивается в реальных границах спрайта; фиктивные области не
  создаются.
- **Crowd** — один `MultiMesh` на модель, поэтому внутри батча нет попиксельного
  Y-sort между экземплярами. Для ближайших NPC используйте Individual или Population.
- **170 000** — это данные + стриминг, а не 170 000 активных анимированных узлов.
  Populations > 20 000 получают «relaxed spacing».
- **Individual** ограничен `max_active_npcs = 300` (настраивается).
- Проверено на Godot 4.3 GL Compatibility. Другие версии/рендереры не тестировались.
- Маски собраны под фиксированные палитры оригинальных ассетов. При замене графики
  пересоберите маски скриптом и проверьте `--preview`.

---

## 9. Быстрая проверка после установки

1. Запустите проект: открывается `demo/showcase.tscn`, HUD показывает
   `5000 UNIQUE CHARACTERS`, `5000 rendered`, `6 models` и `full set cycle ON`.
2. Нажмите `C` — персонажи переключатся с полного цикла на один клип и обратно;
   `R` — новые 5 000 вариантов с другим Seed.
3. Откройте `demo/demo_world.tscn`: должны появиться карта, тёмные панели и два превью.
4. `Generate 4 000` → в статистике `GENERATED 4000`, в галерее `page 1 / 667`.
5. Переключите `Crowd` → `RENDERED 4000`, один батч на модель.
6. `Generate 170 000 Data` → `GENERATED 170000`, узлы не создаются.
7. `Spawn Population` + `Population` → `RENDERED` меньше 170 000, `CHUNKS` > 0.
8. `Save`, `Clear All`, `Load` → население и внешность восстанавливаются.

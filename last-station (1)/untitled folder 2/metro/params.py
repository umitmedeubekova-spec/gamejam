"""Все размеры сцены. Метры. X вправо, Y вглубь, Z вверх, земля -- Z=0."""

import math

SEED = 7

# --- навес: односкатная крыша 12 x 6, уклон вдоль спуска (по Y) ---
CANOPY_Y0 = -2.0              # передняя кромка (над входом), высокая
CANOPY_L = 12.0
CANOPY_Y1 = CANOPY_Y0 + CANOPY_L
CANOPY_W = 6.0
ROOF_X0 = -CANOPY_W * 0.5     # левая кромка (обе кромки на одной высоте)
ROOF_X1 = CANOPY_W * 0.5      # правая кромка
ROOF_Z_ENTRY = 5.00           # высота кровли на входе (Y = -2)
ROOF_SLOPE = 1.0 / 3.0        # уклон 1:3 вдоль спуска (~18.4 град)
ROOF_Z_HIGH = ROOF_Z_ENTRY                          # передняя кромка
ROOF_Z_LOW = ROOF_Z_ENTRY - ROOF_SLOPE * CANOPY_L   # 1.00 на дальнем конце

# --- пространственная ферма ---
TRUSS_BAY = 1.50
TRUSS_YS = tuple(CANOPY_Y0 + i * TRUSS_BAY for i in range(9))
TRUSS_XS = (-3.0, -1.5, 0.0, 1.5, 3.0)
BOT_NODE_DX = 2.25
TRUSS_TOP_R = 0.030           # верхний пояс: труба 60 мм
TRUSS_BOT_R = 0.025           # нижний пояс: труба 50 мм
TRUSS_DIAG_R = 0.020          # раскос: труба 40 мм
TRUSS_NODE_R = 0.060          # узел: шар 120 мм
TRUSS_DEPTH = 0.600           # глубина фермы по нормали к кровле
GLASS_GAP = 0.035
GLASS_T = 0.012
GLASS_TOP = 0.020             # верх стекла над плоскостью кровли
GLASS_MID = GLASS_TOP - GLASS_T * 0.5
GLASS_NX = 4
GLASS_NY = 8

# --- наклонные опоры ---
POST_YS = (-1.5, 2.5, 6.5, 9.5)
POST_TOP_X = 3.10             # верх откинут наружу от оси спуска
POST_BOT_X = 2.85             # основание на плитке за стенкой спуска (она до ±2.66)
POST_BOT_X_FRONT = 2.40       # первая стойка стоит перед спуском, у оси
POST_TOP_DROP = 0.065         # верх основной стойки ниже плоскости кровли
POST_R = 0.085                # труба 170 мм
POST_BASE = 0.34
POST_BASE_T = 0.02
SEC_POST_X = 3.02             # верх вторичных стоек у кромки
SEC_POST_BOT_X = 2.76         # их основания тоже сдвинуты к оси
SEC_POST_TOP_DROP = 0.050     # верх вторичной стойки ниже плоскости кровли
SEC_POST_R = 0.035
SEC_POST_YS = (-0.05, 3.95, 7.95)
TIE_FRAC = 0.82               # связь вдоль навеса, доля высоты стойки
TIE_R = 0.042
DIAG_FRAC_LO = 0.22           # диагональные связи в боковых плоскостях
DIAG_FRAC_HI = 0.55
DIAG_R = 0.022

# --- знак метро: круглый, на тонкой стойке у левой кромки ---
SIGN_POS = (-3.86, -2.05, 4.30)
SIGN_D = 0.95                 # диаметр
SIGN_T = 0.10
SIGN_POST_R = 0.035
SIGN_POST_Z0 = 0.02           # от плитки, а не от нуля

# --- спуск ---
PIT_Y0 = 0.00
PIT_Y1 = 9.00
PIT_HALF_W = 2.40
PIT_DEPTH = 2.90
STEP_COUNT = 16
PIT_LANDING = 0.55
WALL_T = 0.26
PARAPET_H = 0.68
CAP_T = 0.06
CAP_OVER = 0.03
PORTAL_W = 4.30
PORTAL_H = 2.25
TUNNEL_L = 2.60

# --- земля ---
PAVER = 0.60
PAVER_MORTAR = 0.014
SLAB_X0 = -4.40               # левый край плитки
GRASS_X0 = -6.20              # полоса зелени
ROAD_X0 = -12.50
PAVE_Y0 = -16.0
PAVE_Y1 = 26.0
Z_PAVER = 0.02

# --- деревья / кусты слева ---
TREE_X = -5.20
TREE_YS = (-9.5, 0.6, 6.6, 12.6, 18.6, 24.6)
BUSH_X = -4.80
BUSH_YS = (-11.0, -6.0, 0.0, 6.0, 12.0, 18.0)
BG_TREE_X = (-14.5, -16.5, -19.0, -22.0, -25.0)
BG_TREE_Y = (14.0, 24.0, 33.0, 44.0, 55.0)

# --- дом справа: советская жилая застройка ---
BLD_X = 9.20                  # плоскость фасада
BLD_Y0 = -6.00
BLD_Y1 = 36.00
BLD_DEPTH = 13.00
BLD_H = 15.00
BLD_FLOORS = 5
FLOOR_H = 3.00
BLD_AXES = 9
WIN_W = 1.55
WIN_H = 1.55

BLD2_Y0 = 39.0
BLD2_Y1 = 68.0
BLD2_H = 12.5
BLD2_FLOORS = 4

# --- фон ---
BG_BLOCK_Y = (96.0, 106.0, 98.0)

# --- свет ---
SUN_ENERGY = 3.0
SUN_ANGLE = math.radians(3.0)  # мягкие тени
SUN_ELEV = 55.0
SUN_AZIM = 215.0              # солнце сзади-слева: тени каркаса ложатся к камере
SUN_COLOR = (1.0, 0.97, 0.92)
SKY_STRENGTH = 1.20
SKY_AIR = 1.0
SKY_DUST = 2.5
CLOUD_MASK_FROM = (0.30, 0.68)
CLOUD_MASK_TO = (0.0, 0.95)
HDRI_ROT = 0.0
EXPOSURE = -0.75

# --- камера / рендер ---
CAM_POS = (-2.70, -8.00, 1.62)
CAM_TARGET = (0.50, 3.40, 3.00)
LENS = 20.0
SENSOR = 36.0
CLIP_START = 0.05
CLIP_END = 900.0
RES_X = 1920
RES_Y = 1080
SAMPLES = 96


def roof_z(y):
    """Высота плоскости кровли: зависит только от Y (уклон вдоль спуска).

    Y = -2 -> 5.00 м, Y = +10 -> 1.00 м, уклон 1:3 (~18.4 град).
    По X плоскость горизонтальна: обе кромки на одной высоте.
    """
    return ROOF_Z_ENTRY - ROOF_SLOPE * (y - CANOPY_Y0)


def roof_normal():
    """Единичная нормаль к плоскости кровли, направлена вверх."""
    k = math.sqrt(1.0 + ROOF_SLOPE * ROOF_SLOPE)
    return (0.0, ROOF_SLOPE / k, 1.0 / k)


def roof_angle_deg():
    return math.degrees(math.atan(ROOF_SLOPE))


def top_z(y):
    """Ось верхнего пояса под стеклом."""
    return roof_z(y) - 0.045


def bot_z(y):
    """Ось нижнего пояса: на TRUSS_DEPTH ниже по нормали к кровле."""
    k = math.sqrt(1.0 + ROOF_SLOPE * ROOF_SLOPE)
    return roof_z(y) - TRUSS_DEPTH / k


def bot_node_y(y):
    """Смещение нижнего пояса по Y при сносе по нормали."""
    k = math.sqrt(1.0 + ROOF_SLOPE * ROOF_SLOPE)
    return y - TRUSS_DEPTH * ROOF_SLOPE / k


def post_bot_x(y):
    """Низ стойки: перед спуском ближе к оси, дальше -- за стенкой спуска."""
    return POST_BOT_X_FRONT if y < 0.0 else POST_BOT_X


def post_top_z(y):
    """Отметка верха основной стойки под кровлей."""
    return roof_z(y) - POST_TOP_DROP


def sec_post_top_z(y):
    """Отметка верха вторичной стойки под кровлей."""
    return roof_z(y) - SEC_POST_TOP_DROP


def step_rise():
    return PIT_DEPTH / STEP_COUNT


def step_run():
    return (PIT_Y1 - PIT_Y0 - PIT_LANDING) / STEP_COUNT


def step_top(i):
    return -(i + 1) * step_rise()


def step_y(i):
    return PIT_Y0 + (i + 0.5) * step_run()

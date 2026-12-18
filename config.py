APP_TITLE = "Civilization War Simulator"
WINDOW_WIDTH = 1440
WINDOW_HEIGHT = 900
MIN_WINDOW_WIDTH = 1000
MIN_WINDOW_HEIGHT = 640
FPS = 60

DEFAULT_MIN_WIDTH = 120
DEFAULT_MAX_WIDTH = 220
DEFAULT_MIN_HEIGHT = 100
DEFAULT_MAX_HEIGHT = 180
DEFAULT_CIVILIZATIONS = 4

BASE_TILE_SIZE = 10
MIN_ZOOM = 0.35
MAX_ZOOM = 3.0
ZOOM_STEP = 1.15
PAN_MARGIN = 40

PANEL_WIDTH = 270
TOP_BAR_HEIGHT = 58
BOTTOM_BAR_HEIGHT = 34

SIM_STEP = 0.1
SPEEDS = (1, 2, 4, 8)
SIM_FRAME_BUDGET = 0.025

UNIT_STATS = {
    "infantry": {"health": 100, "damage": 12, "speed": 3.0, "range": 1.3, "cooldown": 1.0,
                 "cost": {"food": 30, "wood": 10}},
    "archer": {"health": 60, "damage": 10, "speed": 3.0, "range": 5.0, "cooldown": 1.6,
               "cost": {"food": 25, "wood": 30}},
    "cavalry": {"health": 90, "damage": 14, "speed": 5.5, "range": 1.3, "cooldown": 1.2,
                "cost": {"food": 60, "iron": 12, "gold": 20}},
    "spearman": {"health": 95, "damage": 10, "speed": 2.4, "range": 1.5, "cooldown": 1.1,
                 "cost": {"food": 30, "wood": 20, "iron": 4}},
}
RECRUIT_WEIGHTS = {"infantry": 35, "archer": 25, "cavalry": 18, "spearman": 22}

MAX_UNITS_PER_CIV = 60
STARTING_UNITS = 6
RECRUIT_INTERVAL = 3.0
ECONOMY_INTERVAL = 5.0
BASE_INCOME = {"food": 14, "wood": 9, "stone": 3, "iron": 2, "gold": 3}
DEPOSIT_INCOME = 3

DETECTION_RANGE = 9.0
CHASE_LEASH = 16.0
CHARGE_DISTANCE = 3.0
CHARGE_MULTIPLIER = 2.0
SPEAR_VS_CAVALRY = 2.0

AI_INTERVAL = 2.5
PEACE_PERIOD = 20.0
MIN_ATTACK_SIZE = 8
THREAT_RADIUS = 14.0
RETREAT_RATIO = 1.8
PATHS_PER_STEP = 12

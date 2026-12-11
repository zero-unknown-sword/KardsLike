"""预报"""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[4]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from main import KeywordData

KEYWORD = KeywordData(
    name="预报",
    description="选择一种气象, 并在下个友方回合获得对应的天气",
    icon="",
)

import random

from main import Card, CombatGround, Event, EventType, Player, Zone, cards

CLIMATE_IDS: dict[str, str] = {
    "sunny": "kards:card_blue_sky",
    "rain": "kards:card_mist",
    "storm": "kards:card_gale",
}
"""三种基础气象对应的卡牌 id"""

CLIMATE_SLOTS: dict[str, list[str]] = {
    "sunny": [
        "kards:card_heatwave",
        "kards:card_jungle_fever",
        "kards:card_scorching_sun",
    ],
    "rain": [
        "kards:card_deluge",
        "kards:card_torrential_rain",
        "kards:card_monsoon_rain",
    ],
    "storm": [
        "kards:card_thunderstorm",
        "kards:card_tropical_storm",
        "kards:card_cyclone",
    ],
}
"""每种气象固定三个槽位"""

WEATHER_VARIANTS: dict[str, list[str]] = {
    "kards:card_heatwave": [
        "kards:card_heatwave",
        "kards:card_heatwave_damage",
        "kards:card_heatwave_oc",
    ],
    "kards:card_jungle_fever": [
        "kards:card_jungle_fever",
        "kards:card_jungle_fever_enter",
        "kards:card_jungle_fever_summon",
    ],
    "kards:card_scorching_sun": [
        "kards:card_scorching_sun",
        "kards:card_scorching_sun_air",
        "kards:card_scorching_sun_buff",
    ],
    "kards:card_deluge": [
        "kards:card_deluge",
        "kards:card_deluge_inhibit",
        "kards:card_deluge_enemy_at",
    ],
    "kards:card_torrential_rain": [
        "kards:card_torrential_rain",
        "kards:card_torrential_suppress",
        "kards:card_torrential_draw_discard",
    ],
    "kards:card_monsoon_rain": [
        "kards:card_monsoon_rain",
        "kards:card_monsoon_set_stats",
        "kards:card_monsoon_infantry",
    ],
    "kards:card_thunderstorm": [
        "kards:card_thunderstorm",
        "kards:card_thunderstorm_cost",
        "kards:card_thunderstorm_random5",
    ],
    "kards:card_tropical_storm": [
        "kards:card_tropical_storm",
        "kards:card_tropical_storm_retreat",
        "kards:card_tropical_storm_damage",
    ],
    "kards:card_cyclone": [
        "kards:card_cyclone",
        "kards:card_cyclone_single",
        "kards:card_cyclone_retreat",
    ],
}
"""同名天气的变体池"""


def start_climate_choice(ground: CombatGround, player: Player, source: Card) -> bool:
    """选择蓝天 / 薄雾 / 狂风之一并加入手牌。"""
    choices: list[Card] = []
    for card_id in CLIMATE_IDS.values():
        card = cards.create(card_id)
        card.owner = player
        card.controller = player
        card.zone = Zone.DECK
        choices.append(card)
    return ground.start_card_choice(player, choices, source, destination=Zone.HAND, title="预报")


def set_weather(ground: CombatGround, player: Player, kind: str) -> None:
    """记录玩家当前天气。"""
    ground.current_weather[player] = kind


def start_forecast(ground: CombatGround, player: Player, source: Card, kind: str) -> bool:
    """随机发三张天气, 选择一张, 下个友方回合开始加入手牌。"""
    ground.emit(Event(EventType.FORECAST, player=player, source=source))
    slots = CLIMATE_SLOTS.get(kind)
    if not slots:
        return False
    chosen_ids = [random.choice(WEATHER_VARIANTS[card_id]) for card_id in slots]
    choices: list[Card] = []
    for card_id in chosen_ids:
        card = cards.create(card_id)
        card.owner = player
        card.controller = player
        card.zone = Zone.DECK
        choices.append(card)
    return ground.start_card_choice(
        player,
        choices,
        source,
        destination=Zone.HAND,
        next_turn=True,
        title="预报",
    )

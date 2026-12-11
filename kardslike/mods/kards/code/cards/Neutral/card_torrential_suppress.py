"""骤雨"""
import random
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[5]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from main import (
    CombatGround,
    Card,
    CardData,
    CardType,
    Country,
    DamageType,
    Event,
    EventType,
    Player,
    PlayerKind,
    Procedure,
    Rarity,
)
from mods.kards.code.keywords.forecast import start_climate_choice

def action(card: Card, event: Event, ground: CombatGround) -> None:
    """压制所有敌方单位"""
    player = event.player
    for unit in ground.all_targets():
        if unit.is_unit and unit.controller is not player:
            ground.suppress(unit)

CARD_DATA = CardData(
    type=CardType.ORDER,
    country=Country.NEUTRAL,
    cost=4,
    display_name="骤雨",
    text="压制所有敌方单位。",
    art="torrential_suppress.png",
    rare=Rarity.STANDARD,
    sub_type="weather",
    procedures=[
        Procedure(
            EventType.USE,
            lambda card, event, ground: event.dict.get("source") is card,
            action,
        )
    ],
)

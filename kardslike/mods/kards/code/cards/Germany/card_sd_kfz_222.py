"""Sd KFz 222"""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[5]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from main import (
    BattleGround,
    Card,
    CardData,
    CardType,
    Country,
    Event,
    EventType,
    Player,
    Procedure,
    Rarity,
)
from mods.kards.code.keywords.blitz import KEYWORD as BLITZ


def aura(card: Card, event: Event, ground: BattleGround) -> None:
    """左右相邻的友方陆军 +1 攻击力。"""
    line = card.line
    if line is None:
        return
    try:
        index = line.units.index(card)
    except ValueError:
        return
    for offset in (-1, 1):
        other = index + offset
        if not 0 <= other < len(line.units):
            continue
        unit = line.units[other]
        if (
            unit.controller is card.controller
            and unit.type in (CardType.INFANTRY, CardType.TANK, CardType.ARTILLERY)
        ):
            ground.add_aura(unit, at=1, source=card)


CARD_DATA = CardData(
    type=CardType.TANK,
    country=Country.GERMANY,
    cost=1,
    display_name="Sd KFz 222",
    text="闪击。相邻陆军具有 +1 攻击力。",
    art="sd_kfz_222.png",
    rare=Rarity.LIMITED,
    at=1,
    df=1,
    operation_cost=1,
    keywords=[BLITZ],
    procedures=[Procedure(EventType.LOOP, lambda card, event, ground: True, aura)],
)

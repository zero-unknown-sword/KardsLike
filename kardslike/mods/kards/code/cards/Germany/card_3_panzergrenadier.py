"""第 3 装甲掷弹兵团"""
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
    Procedure,
    Rarity,
)
from mods.kards.code.keywords.blitz import KEYWORD as BLITZ


def _other_german_acted(card: Card, event: Event, ground: BattleGround) -> bool:
    actor = event.dict.get("card")
    return (
        actor is not None
        and actor is not card
        and actor.controller is card.controller
        and actor.country is Country.GERMANY
    )


def _grow(card: Card, event: Event, ground: BattleGround) -> None:
    card.apply_permanent(at=1, df=1)


CARD_DATA = CardData(
    type=CardType.INFANTRY,
    country=Country.GERMANY,
    cost=3,
    display_name="第 3 装甲掷弹兵团",
    text="闪击。其他友方德国单位行动后，本单位获得 +1+1。",
    art="3_panzergrenadier.png",
    rare=Rarity.LIMITED,
    at=3,
    df=3,
    operation_cost=1,
    keywords=[BLITZ],
    procedures=[
        Procedure(EventType.ATTACK, _other_german_acted, _grow),
        Procedure(EventType.MOVE, _other_german_acted, _grow),
    ],
)

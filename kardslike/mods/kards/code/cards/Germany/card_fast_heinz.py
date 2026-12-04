"""古德里安"""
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
    Event,
    EventType,
    Procedure,
    Rarity,
    Zone,
)

def action(card: Card, event: Event, ground: CombatGround) -> None:
    """所有友方德国坦克 +2+1。"""
    for unit in ground.all_targets():
        if (
            unit.is_unit
            and unit.controller is event.player
            and unit.type is CardType.TANK
            and unit.country is Country.GERMANY
        ):
            unit.apply_permanent(at=2, df=1)


CARD_DATA = CardData(
    type=CardType.ORDER,
    country=Country.GERMANY,
    cost=1,
    display_name="古德里安",
    text="使所有友方德国坦克获得 +2+1。",
    art="fast_heinz.png",
    rare=Rarity.ELITE,
    procedures=[
        Procedure(
            EventType.USE,
            lambda card, event, ground: event.dict.get("source") is card,
            action,
        )
    ],
)

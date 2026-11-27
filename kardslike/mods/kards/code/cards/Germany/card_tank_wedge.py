"""装甲楔形阵"""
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
    Zone,
    cards,
)

def target_valid(target: Card, player: Player, ground: BattleGround) -> bool:
    return (
        target.is_unit
        and target.type is CardType.TANK
        and target.country is Country.GERMANY
        and target.controller is player
        and target.line is not None
    )


def action(card: Card, event: Event, ground: BattleGround) -> None:
    player = event.player

    def apply(target: Card) -> None:
        line = target.line
        if line is None:
            return
        index = line.units.index(target)
        for unit in line.units[max(0, index - 1): index + 2]:
            if unit.controller is player:
                unit.apply_permanent(at=1, df=1)

    ground.request_target(player, card, target_valid, apply)


CARD_DATA = CardData(
    type=CardType.ORDER,
    country=Country.GERMANY,
    cost=1,
    display_name="装甲楔形阵",
    text="使 1 个友方德国坦克和其相邻单位获得 +1+1。",
    art="tank_wedge.png",
    rare=Rarity.LIMITED,
    procedures=[
        Procedure(
            EventType.USE,
            lambda card, event, ground: event.dict.get("source") is card,
            action,
            target_valid=target_valid,
        )
    ],
)

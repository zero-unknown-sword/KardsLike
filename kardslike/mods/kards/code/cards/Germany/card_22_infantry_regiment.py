"""第 22 步兵团"""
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
    Player,
    Procedure,
    Rarity,
    Zone,
    cards,
)

def end_turn_draw(card: Card, event: Event, ground: CombatGround) -> bool:
    return (
        card.zone is Zone.BOARD
        and event.player is card.controller
        and ground.front_line.owner is card.controller
        and bool(ground.front_line.units)
    )


CARD_DATA = CardData(
    type=CardType.INFANTRY,
    country=Country.GERMANY,
    cost=2,
    display_name="第 22 步兵团",
    text="友方回合结束时，若前线有友方单位，抽 1 张牌。",
    art="22_infantry_regiment.png",
    rare=Rarity.SPECIAL,
    at=2,
    df=1,
    operation_cost=1,
    procedures=[
        Procedure(
            EventType.TURN_END,
            end_turn_draw,
            lambda card, event, ground: ground.draw(card.controller, card),
        )
    ],
)

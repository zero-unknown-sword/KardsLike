"""长久围困"""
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

def action(card: Card, event: Event, ground: BattleGround) -> None:
    for _ in range(4):
        ground.draw(event.player, card)


CARD_DATA = CardData(
    type=CardType.ORDER,
    country=Country.FINLAND,
    cost=5,
    display_name="长久围困",
    text="抽 4 张牌。下个友方回合结束时，将其弃掉。",
    art="prolonged_siege.png",
    rare=Rarity.SPECIAL,
    procedures=[
        Procedure(
            EventType.USE,
            lambda card, event, ground: event.dict.get("source") is card,
            action,
        )
    ],
)

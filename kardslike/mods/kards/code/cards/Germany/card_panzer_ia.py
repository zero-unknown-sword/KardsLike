"""一号坦克 A 型"""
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

from main import EntryMethod


def deployed(card: Card, event: Event, ground: BattleGround) -> bool:
    return event.card is card and event.method is EntryMethod.DEPLOY


def draw_if_infantry(card: Card, event: Event, ground: BattleGround) -> None:
    if any(unit.type.name == "INFANTRY" for unit in ground.support_lines[card.controller].units):
        ground.draw(card.controller, card)


CARD_DATA = CardData(
    type=CardType.TANK,
    country=Country.GERMANY,
    cost=1,
    display_name="一号坦克 A 型",
    text="部署：若有友方步兵，抽 1 张牌。",
    art="panzer_ia.png",
    rare=Rarity.LIMITED,
    at=1,
    df=2,
    operation_cost=1,
    procedures=[Procedure(EventType.USE, deployed, draw_if_infantry)],
)

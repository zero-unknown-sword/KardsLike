"""35T"""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[5]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from main import CardData, CardType, Country, Rarity

from main import CombatGround, Card, EntryMethod, Event, EventType, Procedure
from mods.kards.code.keywords.blitz import KEYWORD as BLITZ


def deployed_with_infantry(card: Card, event: Event, ground: CombatGround) -> bool:
    """部署时若有友方步兵"""
    return (
        event.card is card
        and event.method is EntryMethod.DEPLOY
        and any(
            unit.type is CardType.INFANTRY
            for unit in ground.support_lines[card.controller].units
        )
    )


def reduce_cost(card: Card, event: Event, ground: CombatGround) -> None:
    """行动花费 -1"""
    card.operation_cost = max(0, card.operation_cost - 1)


CARD_DATA = CardData(
    type=CardType.TANK,
    country=Country.GERMANY,
    cost=2,
    display_name="35T",
    art="panzer_35t.png",
    text="闪击。部署：若有友方步兵，行动花费 -1。",
    rare=Rarity.STANDARD,
    at=2,
    df=2,
    operation_cost=1,
    keywords=[BLITZ],
    procedures=[
        Procedure(
            EventType.USE,
            deployed_with_infantry,
            reduce_cost,
            history="trigger",
            history_detail="行动花费 -1",
        )
    ],
)

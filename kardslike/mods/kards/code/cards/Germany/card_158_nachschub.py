"""第 158 补给营"""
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
from mods.kards.code.keywords.smoke import KEYWORD as SMOKE


def enemy_killed(card: Card, event: Event, ground: CombatGround) -> bool:
    """友方回合中敌方单位被消灭。"""
    if card.zone is not Zone.BOARD or card.last_trigger_turn == ground.turn_count:
        return False
    return (
        event.card is not None
        and event.card.controller is not card.controller
        and event.card.zone is Zone.DISCARD
    )


def gain_credits(card: Card, event: Event, ground: CombatGround) -> None:
    """获得 2 个指挥点，每回合一次。"""
    card.last_trigger_turn = ground.turn_count
    ground.kredits[card.controller].credits += 2


CARD_DATA = CardData(
    type=CardType.INFANTRY,
    country=Country.GERMANY,
    cost=1,
    display_name="第 158 补给营",
    text="烟幕。一回合一次，友方回合中消灭敌方单位时，获得 2 个指挥点。",
    art="158_nachschub.png",
    rare=Rarity.ELITE,
    at=0,
    df=4,
    operation_cost=4,
    keywords=[SMOKE],
    procedures=[Procedure(EventType.LEAVE, enemy_killed, gain_credits)],
)

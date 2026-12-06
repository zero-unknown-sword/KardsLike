"""伊尔-10"""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[5]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from mods.kards.code.keywords.destruction import KEYWORD as DESTRUCTION
from main import (
    CombatGround,
    Card,
    CardData,
    CardType,
    Country,
    Event,
    EventType,
    LeaveMethod,
    Procedure,
    Rarity,
    cards,
)


def destroyed(card: Card, event: Event, ground: CombatGround) -> bool:
    """自身被消灭时触发"""
    return (
        event.dict.get("card") is card
        and event.dict.get("way") == LeaveMethod.DESTROYED
    )


def action(card: Card, event: Event, ground: CombatGround) -> None:
    """召集最后被消灭的友方陆军"""
    player = card.controller
    last = ground.last_destroyed_ground[player]
    if last is None or not last.card_id or not cards.has(last.card_id):
        return
    token = cards.create(last.card_id)
    if not ground.add_unit(player, token):
        ground.move_to_hand(token, player)
        ground.notice = "支援阵线已满，召集的单位进入手牌"


CARD_DATA = CardData(
    type=CardType.FIGHTER,
    country=Country.SOVIET,
    cost=3,
    display_name="伊尔-10",
    text="亡计：召集上个被消灭的友方陆军。",
    art="ilyushin_il10.png",
    rare=Rarity.ELITE,
    at=4,
    df=3,
    operation_cost=1,
    keywords=[DESTRUCTION],
    procedures=[Procedure(EventType.LEAVE, destroyed, action)],
)

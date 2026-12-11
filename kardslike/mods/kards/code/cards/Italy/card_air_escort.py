"""空中护航

KL:
<|使用|>: <源 == 自身> -> /全局. 重放友方单位的非指向性部署
"""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[5]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from main import (
    Card,
    CardData,
    CardType,
    CombatGround,
    Country,
    Event,
    EventType,
    Procedure,
    Rarity,
)
from mods.kards.code.keywords.deployment import replay_deployments


def action(card: Card, event: Event, ground: CombatGround) -> None:
    """触发所有友方单位的非指向性部署效果。

    Args:
        card: 效果所属卡牌
        event: 使用事件
        ground: 战斗全局参数
    """
    replay_deployments(ground, event.player, card)


CARD_DATA = CardData(
    type=CardType.ORDER,
    country=Country.ITALY,
    cost=2,
    display_name="空中护航",
    text="触发所有友方单位的非指向部署。",
    art="air_escort.png",
    rare=Rarity.STANDARD,
    procedures=[
        Procedure(
            EventType.USE,
            lambda card, event, ground: event.dict.get("source") is card,
            action,
        )
    ],
)

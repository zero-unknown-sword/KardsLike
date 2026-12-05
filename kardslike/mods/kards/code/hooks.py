"""KARDS 全局钩子。

部署流程固定为：
部署效果 -> 协力 -> 进入战场

同时注册卡组构筑扩展, 例如流亡的构筑国籍。
"""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from main import (
    Card,
    CardData,
    CombatGround,
    Country,
    DECK_COUNTRY_HOOKS,
    DEPLOY_FALLBACK_HOOKS,
    Player,
)


def resolve_bond(ground: CombatGround, player: Player, card: Card) -> None:
    """在部署效果之后结算协力。

    Args:
        ground: 战斗全局参数
        player: 部署方
        card: 刚部署的单位
    """
    ground.check_bond(player, card)


if resolve_bond not in DEPLOY_FALLBACK_HOOKS:
    DEPLOY_FALLBACK_HOOKS.append(resolve_bond)


def deck_country_exile(
    card: CardData | Card,
    main: Country,
    ally: Country,
) -> Country | None:
    """流亡: 原国家不在主国/盟国时按流亡目标国家构筑。

    Args:
        card: 卡牌或卡牌数据
        main: 主国
        ally: 盟国

    Returns:
        构筑国家, 不需要流亡处理时为 None
    """
    exile_to = card.exile_to
    if exile_to is None or card.country in (main, ally):
        return None
    return exile_to


if deck_country_exile not in DECK_COUNTRY_HOOKS:
    DECK_COUNTRY_HOOKS.append(deck_country_exile)

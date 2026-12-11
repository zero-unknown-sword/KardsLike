"""部署"""

import sys
from pathlib import Path
_ROOT = Path(__file__).resolve().parents[4]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from main import (
    Card,
    CombatGround,
    EntryMethod,
    Event,
    EventType,
    KeywordData,
    Player,
    Procedure,
    Zone,
    logger,
)

KEYWORD = KeywordData(
    name="部署",
    description="部署时触发的效果",
    icon="",
    trigger=EventType.ENTER,
    trigger_condition=lambda card, event, ground: event.card is card
    and event.method == EntryMethod.DEPLOY,
)

DEPLOYMENT_KEYWORD: str = "deployment"
"""部署关键词的 id"""


def is_deployment(procedure: Procedure) -> bool:
    """判断执行器是否为部署效果。

    Args:
        procedure: 执行器

    Returns:
        是否为部署效果
    """
    if procedure.trigger == EventType.USE:
        return True
    return (
        procedure.trigger == EventType.ENTER
        and procedure.trigger_keyword == DEPLOYMENT_KEYWORD
    )


def replay_unit(
    ground: CombatGround,
    player: Player,
    unit: Card,
    source: Card,
) -> int:
    """重放一个单位的非指向性部署执行器。

    Args:
        ground: 战斗全局参数
        player: 部署方
        unit: 被重放的单位
        source: 效果来源卡牌

    Returns:
        实际执行的部署执行器数量
    """
    events: dict[int, Event] = {
        int(EventType.USE): Event(
            EventType.USE,
            card=unit,
            source=source,
            player=player,
            targets=[],
            method=EntryMethod.DEPLOY,
        ),
        int(EventType.ENTER): Event(
            EventType.ENTER,
            card=unit,
            source=source,
            player=player,
            method=EntryMethod.DEPLOY,
        ),
    }
    fired = 0
    for procedure in list(unit.procedures):
        if unit.zone is not Zone.BOARD:
            break
        if not is_deployment(procedure) or procedure.target_valid is not None:
            continue
        pending_before = _has_pending_input(ground)
        procedure.run(unit, events[int(procedure.trigger)], ground)
        if _has_pending_input(ground):
            # 执行器内部请求了目标/选项, 重放无法提供输入, 撤销这次等待
            if not pending_before:
                _clear_pending_input(ground)
            continue
        fired += 1
    return fired


def _has_pending_input(ground: CombatGround) -> bool:
    """当前是否留下了等待玩家输入的状态。

    Args:
        ground: 战斗全局参数

    Returns:
        是否存在等待中的选择
    """
    return (
        ground.pending_target is not None
        or ground.pending_choice is not None
        or ground.pending_selection is not None
        or ground.pending_choose is not None
    )


def _clear_pending_input(ground: CombatGround) -> None:
    """清除重放部署时留下的输入请求。

    Args:
        ground: 战斗全局参数
    """
    if not _has_pending_input(ground):
        return
    logger.warning("重放部署时出现未预期的选择请求, 已清除")
    ground.pending_target = None
    ground.pending_choice = None
    ground.pending_selection = None
    ground.pending_choose = None


def replay_deployments(ground: CombatGround, player: Player, source: Card) -> int:
    """触发所有友方单位的非指向性部署执行器。

    Args:
        ground: 战斗全局参数
        player: 部署方
        source: 效果来源卡牌

    Returns:
        触发的部署执行器数量
    """
    fired = 0
    for unit in ground.units_in_effect_order(player):
        if unit.controller is not player or unit.zone is not Zone.BOARD:
            continue
        fired += replay_unit(ground, player, unit, source)
    return fired

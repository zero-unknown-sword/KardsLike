"""重放部署效果

空中护航等卡牌需要再次触发友方单位的部署效果。这里集中处理:
自动枚举友方场上单位, 只重放不需要玩家选择目标的部署效果。
"""
from __future__ import annotations

import inspect
import re
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from main import CombatGround, Card, EntryMethod, Event, EventType, Player, Procedure, Zone, logger

DEPLOYMENT_KEYWORD: str = "deployment"
"""部署关键词的 id"""

_REQUEST_PATTERN: re.Pattern[str] = re.compile(r"\b(?:request|start)_[a-z_]+\(")
"""需要玩家选择目标或选项的接口调用, 命中即视为指向性"""


def requests_input(procedure: Procedure) -> bool:
    """判断部署效果是否需要玩家选择目标或选项。

    先看流程是否声明了 target_valid, 再检查效果源码里是否调用了
    request_* / start_* 接口, 覆盖"没声明 target_valid 但在效果里
    请求目标或选项"的卡牌。

    Args:
        procedure: 部署流程

    Returns:
        是否需要玩家选择
    """
    if procedure.target_valid is not None:
        return True
    try:
        source = inspect.getsource(procedure.action)
    except (OSError, TypeError):
        return True
    return _REQUEST_PATTERN.search(source) is not None


def is_deployment(procedure: Procedure) -> bool:
    """判断流程是否为部署效果。

    Args:
        procedure: 流程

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
    """重放一个单位的非指向性部署效果。

    Args:
        ground: 战斗全局参数
        player: 部署方
        unit: 被重放的单位
        source: 效果来源卡牌

    Returns:
        触发的部署效果数量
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
        if not is_deployment(procedure) or requests_input(procedure):
            continue
        procedure.run(unit, events[int(procedure.trigger)], ground)
        fired += 1
    _clear_pending_input(ground)
    return fired


def _clear_pending_input(ground: CombatGround) -> None:
    """清理重放过程中意外留下的选择请求, 避免卡住出牌流程。

    Args:
        ground: 战斗全局参数
    """
    if (
        ground.pending_target is None
        and ground.pending_choice is None
        and ground.pending_selection is None
        and ground.pending_choose is None
    ):
        return
    logger.warning("重放部署时出现未预期的选择请求, 已清除")
    ground.pending_target = None
    ground.pending_choice = None
    ground.pending_selection = None
    ground.pending_choose = None


def replay_deployments(ground: CombatGround, player: Player, source: Card) -> int:
    """触发所有友方单位的非指向性部署效果。

    Args:
        ground: 战斗全局参数
        player: 部署方
        source: 效果来源卡牌

    Returns:
        触发的部署效果数量
    """
    fired = 0
    for unit in ground.units_in_effect_order(player):
        if unit.controller is not player or unit.zone is not Zone.BOARD:
            continue
        fired += replay_unit(ground, player, unit, source)
    return fired

"""KARDS mod 卡牌常用导入与常量。

卡牌文件可以只写一行:

    from mods.kards.code.common import *

就能拿到核心类型、常用事件、全部关键词对象, 以及天气/老兵等
mod 内通用工具, 不必逐个 import。
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable

_ROOT = Path(__file__).resolve().parents[3]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from main import (
    MAX_STAT,
    Card,
    CardData,
    CardTag,
    CardType,
    CombatGround,
    Country,
    DamageType,
    EntryMethod,
    Event,
    EventType,
    Player,
    Procedure,
    Rarity,
    Zone,
    cards,
    logger,
)
from mods.kards import VeteranProfile

from mods.kards.code.keywords.act import KEYWORD as ACT
from mods.kards.code.keywords.ambush import KEYWORD as AMBUSH
from mods.kards.code.keywords.armor import KEYWORD as ARMOR
from mods.kards.code.keywords.blitz import KEYWORD as BLITZ
from mods.kards.code.keywords.bond import KEYWORD as BOND
from mods.kards.code.keywords.countdown import KEYWORD as COUNTDOWN
from mods.kards.code.keywords.deployment import KEYWORD as DEPLOYMENT
from mods.kards.code.keywords.deployment import replay_deployments
from mods.kards.code.keywords.destruction import KEYWORD as DESTRUCTION
from mods.kards.code.keywords.develop import KEYWORD as DEVELOP
from mods.kards.code.keywords.exile import KEYWORD as EXILE
from mods.kards.code.keywords.forecast import KEYWORD as FORECAST
from mods.kards.code.keywords.fury import KEYWORD as FURY
from mods.kards.code.keywords.guard import KEYWORD as GUARD
from mods.kards.code.keywords.guarded import KEYWORD as GUARDED
from mods.kards.code.keywords.immune import KEYWORD as IMMUNE
from mods.kards.code.keywords.intel import KEYWORD as INTEL
from mods.kards.code.keywords.pfwd import KEYWORD as PFWD
from mods.kards.code.keywords.shock import KEYWORD as SHOCK
from mods.kards.code.keywords.smoke import KEYWORD as SMOKE
from mods.kards.code.keywords.suppressed import KEYWORD as SUPPRESSED
from mods.kards.code.keywords.veteran import KEYWORD as VETERAN

VETERAN_KEY: str = "veteran"
"""CardData.addition 中存放老兵档案的键名"""


def veteran_profile(card: Card) -> VeteranProfile | None:
    """读取单位的老兵档案。

    Args:
        card: 卡牌

    Returns:
        老兵档案, 卡牌未注册老兵时为 None
    """
    profile = card.addition.get(VETERAN_KEY)
    return profile if isinstance(profile, dict) else None


def promote(card: Card, ground: CombatGround) -> bool:
    """将单位升为老兵。

    只替换单位自身的基础数据与基础效果, 保留其他卡牌赋予的
    永久属性、临时关键词、外部效果和光环。

    Args:
        card: 要升级的单位
        ground: 战斗全局参数

    Returns:
        是否成功升级
    """
    profile = veteran_profile(card)
    if profile is None or not card.is_unit or card.has_keyword("veteran"):
        return False

    base_procedures = profile.get("base_procedures", [])
    base_procedures_all = profile.get("procedures", [])
    old_base_keywords = set(card.base_keywords)
    old_base_tags = set(card.base_tags)
    external_keywords = [keyword for keyword in card.keywords if keyword not in old_base_keywords]
    external_tags = set(card.tags) - old_base_tags
    external_procedures = [p for p in card.procedures if p not in base_procedures]
    aura_at = card.aura_at
    aura_keywords = set(card.aura_keywords)
    operation_cost_delta = card.operation_cost - card.initial_operation_cost

    card.clear_auras()
    card.initial_at = profile["at"]
    card.initial_df = profile["df"]
    card.initial_operation_cost = profile["operation_cost"]
    card.base_keywords = [*profile.get("keywords", []), "veteran"]
    card.base_tags = list(profile.get("base_tags", []))
    card.base_procedures = list(base_procedures_all)
    card.procedures = [*base_procedures_all, *external_procedures]
    card.keywords = list(dict.fromkeys([*card.base_keywords, *external_keywords]))
    card.aura_keywords = aura_keywords
    card.tags = set(card.base_tags) | external_tags
    card.art = profile["art"]
    card.text = profile.get("text", "")
    card.aura_at = aura_at
    card.at = min(MAX_STAT, profile["at"] + card.at_bonus + aura_at)
    card.df = min(MAX_STAT, profile["df"] + card.df_bonus)
    card.max_df = card.df
    card.operation_cost = profile["operation_cost"] + operation_cost_delta
    on_promote = profile.get("on_promote")
    if on_promote is not None:
        on_promote(card, ground)
    return True


def veteran_procedure(
    profile: VeteranProfile,
    trigger: EventType,
    condition: Callable[[Card, Event, CombatGround], bool],
) -> Procedure:
    """创建一个满足条件后升为老兵的基础效果。

    Args:
        profile: 老兵档案
        trigger: 触发事件
        condition: 触发条件

    Returns:
        升级流程
    """
    def action(card: Card, event: Event, ground: CombatGround) -> None:
        promote(card, ground)

    return Procedure(trigger, condition, action)

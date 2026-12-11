"""KARDS mod 卡牌常用导入与常量。

卡牌文件可以只写一行:

    from mods.kards.code.common import *

就能拿到核心类型、常用事件、全部关键词对象, 以及天气/老兵等
mod 内通用工具, 不必逐个 import。
"""
from __future__ import annotations

import random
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

CLIMATE_IDS: dict[str, str] = {
    "sunny": "kards:card_blue_sky",
    "rain": "kards:card_mist",
    "storm": "kards:card_gale",
}
"""三种基础气象对应的卡牌 id"""

CLIMATE_SLOTS: dict[str, list[str]] = {
    "sunny": [
        "kards:card_heatwave",
        "kards:card_jungle_fever",
        "kards:card_scorching_sun",
    ],
    "rain": [
        "kards:card_deluge",
        "kards:card_torrential_rain",
        "kards:card_monsoon_rain",
    ],
    "storm": [
        "kards:card_thunderstorm",
        "kards:card_tropical_storm",
        "kards:card_cyclone",
    ],
}
"""每种气象固定三个槽位"""

WEATHER_VARIANTS: dict[str, list[str]] = {
    "kards:card_heatwave": [
        "kards:card_heatwave",
        "kards:card_heatwave_damage",
        "kards:card_heatwave_oc",
    ],
    "kards:card_jungle_fever": [
        "kards:card_jungle_fever",
        "kards:card_jungle_fever_enter",
        "kards:card_jungle_fever_summon",
    ],
    "kards:card_scorching_sun": [
        "kards:card_scorching_sun",
        "kards:card_scorching_sun_air",
        "kards:card_scorching_sun_buff",
    ],
    "kards:card_deluge": [
        "kards:card_deluge",
        "kards:card_deluge_inhibit",
        "kards:card_deluge_enemy_at",
    ],
    "kards:card_torrential_rain": [
        "kards:card_torrential_rain",
        "kards:card_torrential_suppress",
        "kards:card_torrential_draw_discard",
    ],
    "kards:card_monsoon_rain": [
        "kards:card_monsoon_rain",
        "kards:card_monsoon_set_stats",
        "kards:card_monsoon_infantry",
    ],
    "kards:card_thunderstorm": [
        "kards:card_thunderstorm",
        "kards:card_thunderstorm_cost",
        "kards:card_thunderstorm_random5",
    ],
    "kards:card_tropical_storm": [
        "kards:card_tropical_storm",
        "kards:card_tropical_storm_retreat",
        "kards:card_tropical_storm_damage",
    ],
    "kards:card_cyclone": [
        "kards:card_cyclone",
        "kards:card_cyclone_single",
        "kards:card_cyclone_retreat",
    ],
}
"""同名天气的变体池"""

VETERAN_KEY: str = "veteran"
"""CardData.addition 中存放老兵档案的键名"""


def start_climate_choice(
    ground: CombatGround,
    player: Player,
    source: Card,
) -> bool:
    """
    选择蓝天 / 薄雾 / 狂风之一

    Args:
        ground: 战斗全局参数
        player: 选择方
        source: 效果来源

    Returns:
        是否成功开始选择
    """
    choices: list[Card] = []
    for card_id in CLIMATE_IDS.values():
        card = cards.create(card_id)
        card.owner = player
        card.controller = player
        card.zone = Zone.DECK
        choices.append(card)
    return ground.start_card_choice(
        player,
        choices,
        source,
        destination=Zone.HAND,
        title="预报",
    )


def set_weather(ground: CombatGround, player: Player, kind: str) -> None:
    """
    记录玩家当前天气

    Args:
        ground: 战斗全局参数
        player: 玩家
        kind: sunny / rain / storm
    """
    ground.current_weather[player] = kind


def start_forecast(
    ground: CombatGround,
    player: Player,
    source: Card,
    kind: str,
) -> bool:
    """
    随机发三张天气, 选择一张, 下个友方回合开始加入手牌

    Args:
        ground: 战斗全局参数
        player: 玩家
        source: 气象来源

    Returns:
        是否成功开始选择
    """
    ground.emit(Event(EventType.FORECAST, player=player, source=source))
    slots = CLIMATE_SLOTS.get(kind)
    if not slots:
        return False
    chosen_ids = [random.choice(WEATHER_VARIANTS[card_id]) for card_id in slots]
    choices: list[Card] = []
    for card_id in chosen_ids:
        card = cards.create(card_id)
        card.owner = player
        card.controller = player
        card.zone = Zone.DECK
        choices.append(card)
    return ground.start_card_choice(
        player,
        choices,
        source,
        destination=Zone.HAND,
        next_turn=True,
        title="预报",
    )


def add_turn_hook(
    ground: CombatGround,
    player: Player,
    trigger: int,
    handler: Callable[[Event, CombatGround], None],
    cleanup: Callable[[], None] | None = None,
) -> None:
    """
    添加只持续到本回合结束的钩子

    Args:
        ground: 战斗全局参数
        player: 生效玩家
        trigger: 监听事件
        handler: 事件处理函数
        cleanup: 清理函数
    """
    def on_end(event: Event, ground: CombatGround) -> None:
        if event.player is not player:
            return
        handlers = ground.hooks.get(trigger, [])
        if handler in handlers:
            handlers.remove(handler)
        end_handlers = ground.hooks.get(EventType.TURN_END, [])
        if on_end in end_handlers:
            end_handlers.remove(on_end)
        if cleanup is not None:
            cleanup()

    ground.add_hook(trigger, handler)
    ground.add_hook(EventType.TURN_END, on_end)


def add_end_cleanup(
    ground: CombatGround,
    player: Player,
    cleanup: Callable[[], None],
) -> None:
    """
    只在本回合结束时执行一次清理

    Args:
        ground: 战斗全局参数
        player: 生效玩家
        cleanup: 清理函数
    """
    def on_end(event: Event, ground: CombatGround) -> None:
        if event.player is not player:
            return
        end_handlers = ground.hooks.get(EventType.TURN_END, [])
        if on_end in end_handlers:
            end_handlers.remove(on_end)
        cleanup()

    ground.add_hook(EventType.TURN_END, on_end)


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

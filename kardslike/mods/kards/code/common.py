"""KARDS mod 卡牌常用导入与常量。

卡牌文件可以只写一行:

    from mods.kards.code.common import *

就能拿到核心类型、常用事件、全部关键词对象, 以及天气/老兵等
mod 内通用工具, 不必逐个 import。
"""
from __future__ import annotations

import sys
from pathlib import Path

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

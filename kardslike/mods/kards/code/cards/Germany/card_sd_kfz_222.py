"""Sd KFz 222"""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[5]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from main import (
    BattleGround,
    Card,
    CardData,
    CardType,
    Country,
    Event,
    EventType,
    Player,
    Procedure,
    Rarity,
    Zone,
    cards,
)

from mods.kards.code.keywords.blitz import KEYWORD as BLITZ


CARD_DATA = CardData(
    type=CardType.TANK,
    country=Country.GERMANY,
    cost=1,
    display_name="Sd KFz 222",
    text="闪击。相邻陆军具有 +1 攻击力。",
    art="sd_kfz_222.png",
    rare=Rarity.LIMITED,
    at=1,
    df=1,
    operation_cost=1,
    keywords=[BLITZ],
)

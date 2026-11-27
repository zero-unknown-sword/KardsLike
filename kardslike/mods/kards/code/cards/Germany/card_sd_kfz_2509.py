"""Sd Kfz 250/9"""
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
    Procedure,
    Rarity,
    Zone,
)

CARD_DATA = CardData(
    type=CardType.TANK,
    country=Country.GERMANY,
    cost=1,
    display_name="Sd Kfz 250/9",
    text="抽 1 张牌时，具有 +2 攻击力，直到回合结束。",
    art="sd_kfz_2509.png",
    rare=Rarity.STANDARD,
    at=1,
    df=2,
    operation_cost=1,
)

"""前线与家乡"""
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

CARD_DATA = CardData(
    type=CardType.ORDER,
    country=Country.GERMANY,
    cost=4,
    display_name="前线与家乡",
    text="在第四回合抽取。使卡组中所有奇数花费的德国卡牌获得 -1 花费。",
    art="front_and_homeland.png",
    rare=Rarity.ELITE,
)

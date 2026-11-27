"""第 30 步兵团"""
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
    type=CardType.INFANTRY,
    country=Country.GERMANY,
    cost=1,
    display_name="第 30 步兵团",
    text="闪击。友方德国单位行动后，本单位获得 -1 行动花费。",
    art="30_infantry_regiment.png",
    rare=Rarity.STANDARD,
    at=4,
    df=4,
    operation_cost=4,
    keywords=[BLITZ],
)

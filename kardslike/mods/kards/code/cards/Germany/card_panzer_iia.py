"""二号坦克 A 型"""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[5]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from main import (
    CombatGround,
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

from mods.kards.code.keywords.blitz import KEYWORD as BLITZ
from mods.kards.code.keywords.smoke import KEYWORD as SMOKE

CARD_DATA = CardData(
    type=CardType.TANK,
    country=Country.GERMANY,
    cost=1,
    display_name="二号坦克 A 型",
    text="闪击。烟幕。",
    art="panzer_iia.png",
    rare=Rarity.STANDARD,
    at=1,
    df=3,
    operation_cost=1,
    keywords=[BLITZ, SMOKE],
)

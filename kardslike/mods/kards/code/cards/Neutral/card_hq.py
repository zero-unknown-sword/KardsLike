"""总部"""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[5]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from main import CardData, CardType, Country, Rarity

CARD_DATA = CardData(
    type=CardType.HQ,
    country=Country.NEUTRAL,
    cost=0,
    display_name="总部",
    text="",
    art="hq_placeholder.png",
    rare=Rarity.NONE,
    at=0,
    df=20,
)

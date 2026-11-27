"""恩尼格玛"""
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

def draw_to_parity(card: Card, event: Event, ground: BattleGround) -> None:
    player = event.player
    enemy = player.opponent
    while (
        len(ground.hands[player].cards) < len(ground.hands[enemy].cards)
        and len(ground.hands[player].cards) < ground.hands[player].MAX_CARDS
    ):
        ground.draw(player, card)


CARD_DATA = CardData(
    type=CardType.ORDER,
    country=Country.GERMANY,
    cost=4,
    display_name="恩尼格玛",
    text="抽数张牌，直到友方手牌数与敌方相同。",
    art="enigma.png",
    rare=Rarity.SPECIAL,
    procedures=[
        Procedure(
            EventType.USE,
            lambda card, event, ground: event.dict.get("source") is card,
            draw_to_parity,
        )
    ],
)

"""长久围困"""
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
    TURN_END_HOOKS,
)
from card_flows import discard_cards

DISCARD_TAG = "DISCARD_NEXT_END"


def _discard_delayed(ground: BattleGround, player: Player) -> None:
    """下个友方回合结束时弃掉围困抽到的牌。"""
    cards = [
        card
        for card in ground.hands[player].cards
        if DISCARD_TAG in card.tags and getattr(card, "discard_after_turn", 99) < ground.turn_count
    ]
    if cards:
        discard_cards(ground, player, cards)


TURN_END_HOOKS.append(_discard_delayed)


def action(card: Card, event: Event, ground: BattleGround) -> None:
    for _ in range(4):
        drawn = ground.draw(event.player, card)
        if drawn is not None:
            drawn.tags.add(DISCARD_TAG)
            drawn.discard_after_turn = ground.turn_count


CARD_DATA = CardData(
    type=CardType.ORDER,
    country=Country.FINLAND,
    cost=5,
    display_name="长久围困",
    text="抽 4 张牌。下个友方回合结束时，将其弃掉。",
    art="prolonged_siege.png",
    rare=Rarity.SPECIAL,
    procedures=[
        Procedure(
            EventType.USE,
            lambda card, event, ground: event.dict.get("source") is card,
            action,
        )
    ],
)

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
    TURN_START_HOOKS,
    Zone,
)


def _front_and_homeland(ground: BattleGround) -> None:
    """第四回合开始：若还在卡组，抽取；然后让卡组奇数费德国牌 -1K。"""
    player = ground.turn_owner
    if ground.turns_taken[player] != 4:
        return
    deck = ground.decks[player]
    target = next(
        (c for c in deck.cards if c.card_id == "kards:card_front_and_homeland"),
        None,
    )
    if target is None:
        return
    ground.move_to_hand(target, player)
    for card in list(ground.decks[player].cards):
        if card.country is Country.GERMANY and card.cost % 2 == 1:
            card.apply_permanent(cost=-1)


TURN_START_HOOKS.append(_front_and_homeland)


def action(card: Card, event: Event, ground: BattleGround) -> None:
    """手动打出时只处理卡组减费。"""
    player = event.player
    for item in list(ground.decks[player].cards):
        if item.country is Country.GERMANY and item.cost % 2 == 1:
            item.apply_permanent(cost=-1)


CARD_DATA = CardData(
    type=CardType.ORDER,
    country=Country.GERMANY,
    cost=4,
    display_name="前线与家乡",
    text="在第四回合抽取。使卡组中的所有奇数花费的德国卡牌获得 -1 花费。",
    art="front_and_homeland.png",
    rare=Rarity.ELITE,
    procedures=[
        Procedure(
            EventType.USE,
            lambda card, event, ground: event.dict.get("source") is card,
            action,
        )
    ],
)

"""卡牌流程辅助：弃牌等通用动作。"""
from __future__ import annotations

from typing import TYPE_CHECKING, Iterable

if TYPE_CHECKING:
    from main import CombatGround, Card, Player


def discard_cards(
    ground: "CombatGround",
    player: "Player",
    cards: Iterable["Card"],
) -> int:
    """把指定手牌弃掉，返回实际弃牌数。"""
    count = 0
    for card in list(cards):
        if card in ground.hands[player].cards:
            ground.discard_card(player, card)
            count += 1
    return count


def discard_random(
    ground: "CombatGround",
    player: "Player",
    count: int,
) -> int:
    """随机弃掉指定数量的手牌。"""
    hand = list(ground.hands[player].cards)
    if not hand:
        return 0
    import random

    random.shuffle(hand)
    return discard_cards(ground, player, hand[:max(0, count)])

"""
Bot strategy implementation for UNO.

Enhanced decision-making with:
- Phase 3: Opponent blocking, color abundance, multi-factor scoring
- Phase 4: Uses game state from /event tracking (turn order, live card counts)
- Phase 5: Card counting to prefer plays harder for opponents to follow
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from uno_bot_challenge.game_logic import find_legal_cards, get_card_point_value
from uno_bot_challenge.models import (
    Card,
    CardValue,
    DrawAction,
    HandCard,
    Opponent,
    PlayCardAction,
    PlayResponse,
)

if TYPE_CHECKING:
    from uno_bot_challenge.state import GameState


def choose_move(
    hand: list[HandCard],
    top_card: Card,
    opponents: list[Opponent],
    game_state: Optional["GameState"] = None,
) -> PlayResponse:
    """
    Choose the best move given the current game state.

    Scores every legal card across multiple factors and plays the highest-scoring one.
    Falls back to draw when no legal cards exist.

    Args:
        hand: Cards in our hand
        top_card: Current top of discard pile
        opponents: All other players with their current card counts
        game_state: Optional tracked state (turn order, played cards, scores)

    Returns:
        PlayCardAction or DrawAction
    """
    legal_cards = find_legal_cards(hand, top_card)

    if not legal_cards:
        return DrawAction(action="draw")

    scored = [
        (card, _score_card(card, hand, top_card, opponents, game_state))
        for card in legal_cards
    ]
    best_card = max(scored, key=lambda x: x[1])[0]
    return PlayCardAction(action="play_card", cardId=best_card.id)


def _score_card(
    card: HandCard,
    hand: list[HandCard],
    top_card: Card,
    opponents: list[Opponent],
    game_state: Optional["GameState"],
) -> float:
    """
    Compute a composite score for playing a card. Higher = better choice.

    Factors (in rough order of impact):
    1. Base penalty value  — prefer playing high-value cards (reduces loss penalty)
    2. Opponent blocking   — huge bonus for skip/draw_two vs. a player about to win
    3. Endgame planning    — when hand is small, favour plays that keep options open
    4. Color abundance     — play from colors we hold most of (preserves flexibility)
    5. Card counting       — prefer top cards that are hard for next opponent to follow
    6. Score adaptation    — slightly more aggressive scoring when we're behind
    """
    score = 0.0
    hand_size = len(hand)
    point_val = get_card_point_value(card)

    # ------------------------------------------------------------------
    # 1. Base penalty value (×2 weight)
    # ------------------------------------------------------------------
    score += point_val * 2

    # ------------------------------------------------------------------
    # 2. Opponent blocking — skip / draw_two tactical bonus
    # ------------------------------------------------------------------
    if card.value in (CardValue.SKIP, CardValue.DRAW_TWO):
        next_count = _next_player_card_count(opponents, game_state)
        if next_count is not None:
            if next_count <= 1:
                score += 100  # Critical: prevent opponent from winning
            elif next_count <= 2:
                score += 60
            elif next_count <= 3:
                score += 30
            elif next_count >= 6:
                score -= 5   # Low value when opponent has many cards
        else:
            # No turn-order info: target whoever has fewest cards
            if opponents:
                min_cards = min(o.cardCount for o in opponents)
                if min_cards <= 1:
                    score += 100
                elif min_cards <= 2:
                    score += 60
                elif min_cards <= 3:
                    score += 30

    # ------------------------------------------------------------------
    # 3. Endgame planning — when we have 1–3 cards, chain matters
    # ------------------------------------------------------------------
    if hand_size <= 3:
        remaining_after = [c for c in hand if c.id != card.id]
        # How many of our remaining cards could be played on this card if it becomes top?
        future_playable = sum(
            1 for c in remaining_after
            if c.color == card.color or c.value == card.value
        )
        score += future_playable * 25

    # ------------------------------------------------------------------
    # 4. Color abundance — play from colors we hold the most of
    # ------------------------------------------------------------------
    same_color = sum(1 for c in hand if c.color == card.color)
    if same_color >= 3:
        score += 15
    elif same_color >= 2:
        score += 8

    # ------------------------------------------------------------------
    # 5. Card counting — prefer cards that leave a top card hard to match
    # ------------------------------------------------------------------
    if game_state is not None:
        deck_counts = game_state.get_remaining_deck_counts()
        total_remaining = sum(deck_counts.values())
        if total_remaining > 0:
            # Count deck cards that can follow this card (same color OR same value)
            matching = sum(
                cnt for (c, v), cnt in deck_counts.items()
                if c == card.color or v == card.value
            )
            match_ratio = matching / total_remaining
            # Penalise easy-to-follow plays (opponents more likely to respond)
            score -= match_ratio * 8

    # ------------------------------------------------------------------
    # 6. Score-based adaptation — be more aggressive when behind
    # ------------------------------------------------------------------
    if game_state is not None and game_state.is_behind_in_score():
        score *= 1.15

    return score


def _next_player_card_count(
    opponents: list[Opponent],
    game_state: Optional["GameState"],
) -> Optional[int]:
    """
    Return the card count of the player who acts immediately after us.

    Uses game_state turn order if available; otherwise returns None so the
    caller can fall back to the minimum opponent count.
    """
    if game_state is not None:
        count = game_state.get_next_player_card_count()
        if count is not None:
            return count
    return None


# ---------------------------------------------------------------------------
# Legacy entry point — kept for backwards compatibility with existing tests
# ---------------------------------------------------------------------------

def choose_move_mvp(hand: list[HandCard], top_card: Card) -> PlayResponse:
    """MVP strategy (legacy): delegates to choose_move with no state."""
    return choose_move(hand, top_card, opponents=[], game_state=None)

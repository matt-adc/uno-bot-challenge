"""
Unit tests for strategy module.
"""

import pytest
from uno_bot_challenge.models import Card, CardColor, CardValue, DrawAction, HandCard, PlayCardAction
from uno_bot_challenge.strategy import choose_move_mvp


class TestChooseMoveMVP:
    """Test MVP strategy function."""

    def test_no_legal_cards_draws(self):
        """Test that bot draws when no legal cards available."""
        hand = [
            HandCard(id="c1", color=CardColor.BLUE, value=CardValue.FIVE),
            HandCard(id="c2", color=CardColor.GREEN, value=CardValue.THREE),
        ]
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)

        move = choose_move_mvp(hand, top_card)

        assert isinstance(move, DrawAction)
        assert move.action == "draw"

    def test_plays_highest_value_card(self):
        """Test that bot plays highest-value legal card."""
        hand = [
            HandCard(id="c1", color=CardColor.RED, value=CardValue.FIVE),
            HandCard(id="c2", color=CardColor.RED, value=CardValue.NINE),
            HandCard(id="c3", color=CardColor.BLUE, value=CardValue.TWO),
        ]
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)

        move = choose_move_mvp(hand, top_card)

        assert isinstance(move, PlayCardAction)
        assert move.action == "play_card"
        assert move.cardId == "c2"  # The 9 (highest value)

    def test_prefers_special_card_over_number(self):
        """Test that special cards (10 points) are preferred over number cards."""
        hand = [
            HandCard(id="c1", color=CardColor.RED, value=CardValue.NINE),
            HandCard(id="c2", color=CardColor.RED, value=CardValue.SKIP),
            HandCard(id="c3", color=CardColor.BLUE, value=CardValue.TWO),
        ]
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)

        move = choose_move_mvp(hand, top_card)

        assert isinstance(move, PlayCardAction)
        assert move.cardId == "c2"  # Skip (10 points) over 9

    def test_plays_draw_two_over_skip(self):
        """Test that draw_two and skip are treated equally (both 10 points)."""
        # Since they're equal value, should play the first one found (max is stable)
        hand = [
            HandCard(id="c1", color=CardColor.RED, value=CardValue.SKIP),
            HandCard(id="c2", color=CardColor.RED, value=CardValue.DRAW_TWO),
        ]
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)

        move = choose_move_mvp(hand, top_card)

        assert isinstance(move, PlayCardAction)
        # Both are 10 points, so either is acceptable
        assert move.cardId in ["c1", "c2"]

    def test_single_legal_card(self):
        """Test with only one legal card."""
        hand = [
            HandCard(id="c1", color=CardColor.BLUE, value=CardValue.FIVE),
            HandCard(id="c2", color=CardColor.RED, value=CardValue.TWO),
            HandCard(id="c3", color=CardColor.GREEN, value=CardValue.EIGHT),
        ]
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)

        move = choose_move_mvp(hand, top_card)

        assert isinstance(move, PlayCardAction)
        assert move.cardId == "c2"  # Only legal card

    def test_all_cards_legal_picks_highest(self):
        """Test when all cards are legal."""
        hand = [
            HandCard(id="c1", color=CardColor.RED, value=CardValue.FIVE),
            HandCard(id="c2", color=CardColor.RED, value=CardValue.SEVEN),
            HandCard(id="c3", color=CardColor.RED, value=CardValue.NINE),
        ]
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)

        move = choose_move_mvp(hand, top_card)

        assert isinstance(move, PlayCardAction)
        assert move.cardId == "c3"  # The 9 (highest)

    def test_value_match_over_color_match(self):
        """Test that value match is treated same as color match."""
        # Both are legal, should pick highest value
        hand = [
            HandCard(id="c1", color=CardColor.RED, value=CardValue.THREE),  # Color match
            HandCard(id="c2", color=CardColor.BLUE, value=CardValue.SEVEN),  # Value match
        ]
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)

        move = choose_move_mvp(hand, top_card)

        assert isinstance(move, PlayCardAction)
        assert move.cardId == "c2"  # 7 is higher than 3

    def test_zero_card(self):
        """Test handling of zero-value cards."""
        hand = [
            HandCard(id="c1", color=CardColor.RED, value=CardValue.ZERO),
            HandCard(id="c2", color=CardColor.RED, value=CardValue.FIVE),
        ]
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)

        move = choose_move_mvp(hand, top_card)

        assert isinstance(move, PlayCardAction)
        assert move.cardId == "c2"  # 5 over 0

    def test_only_zero_card_legal(self):
        """Test playing zero when it's the only legal card."""
        hand = [
            HandCard(id="c1", color=CardColor.RED, value=CardValue.ZERO),
            HandCard(id="c2", color=CardColor.BLUE, value=CardValue.FIVE),
        ]
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)

        move = choose_move_mvp(hand, top_card)

        assert isinstance(move, PlayCardAction)
        assert move.cardId == "c1"  # Only legal card (0 is legal)

    def test_empty_hand_would_draw(self):
        """Test edge case of empty hand (would draw)."""
        hand = []
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)

        move = choose_move_mvp(hand, top_card)

        assert isinstance(move, DrawAction)
        assert move.action == "draw"

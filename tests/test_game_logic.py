"""
Unit tests for game_logic module.
"""

import pytest
from uno_bot_challenge.game_logic import (
    calculate_hand_value,
    find_card_by_id,
    find_legal_cards,
    get_card_point_value,
    is_legal_play,
    validate_play_card,
)
from uno_bot_challenge.models import Card, CardColor, CardValue, HandCard


class TestIsLegalPlay:
    """Test is_legal_play function."""

    def test_color_match(self):
        """Test that matching color is legal."""
        hand_card = HandCard(id="c1", color=CardColor.RED, value=CardValue.FIVE)
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)
        assert is_legal_play(hand_card, top_card) is True

    def test_value_match(self):
        """Test that matching value is legal."""
        hand_card = HandCard(id="c1", color=CardColor.BLUE, value=CardValue.SEVEN)
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)
        assert is_legal_play(hand_card, top_card) is True

    def test_both_match(self):
        """Test that matching both color and value is legal."""
        hand_card = HandCard(id="c1", color=CardColor.RED, value=CardValue.SEVEN)
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)
        assert is_legal_play(hand_card, top_card) is True

    def test_no_match(self):
        """Test that no match is illegal."""
        hand_card = HandCard(id="c1", color=CardColor.BLUE, value=CardValue.FIVE)
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)
        assert is_legal_play(hand_card, top_card) is False

    def test_special_card_color_match(self):
        """Test special card with color match."""
        hand_card = HandCard(id="c1", color=CardColor.RED, value=CardValue.SKIP)
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)
        assert is_legal_play(hand_card, top_card) is True

    def test_special_card_value_match(self):
        """Test special card with value match."""
        hand_card = HandCard(id="c1", color=CardColor.BLUE, value=CardValue.SKIP)
        top_card = Card(color=CardColor.RED, value=CardValue.SKIP)
        assert is_legal_play(hand_card, top_card) is True

    def test_draw_two_on_draw_two(self):
        """Test draw_two on draw_two (value match)."""
        hand_card = HandCard(id="c1", color=CardColor.BLUE, value=CardValue.DRAW_TWO)
        top_card = Card(color=CardColor.RED, value=CardValue.DRAW_TWO)
        assert is_legal_play(hand_card, top_card) is True


class TestFindLegalCards:
    """Test find_legal_cards function."""

    def test_multiple_legal_cards(self):
        """Test finding multiple legal cards."""
        hand = [
            HandCard(id="c1", color=CardColor.RED, value=CardValue.FIVE),
            HandCard(id="c2", color=CardColor.BLUE, value=CardValue.SKIP),
            HandCard(id="c3", color=CardColor.RED, value=CardValue.DRAW_TWO),
            HandCard(id="c4", color=CardColor.GREEN, value=CardValue.ZERO),
        ]
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)
        legal = find_legal_cards(hand, top_card)

        assert len(legal) == 2
        assert legal[0].id == "c1"
        assert legal[1].id == "c3"

    def test_no_legal_cards(self):
        """Test when no cards are legal."""
        hand = [
            HandCard(id="c1", color=CardColor.BLUE, value=CardValue.FIVE),
            HandCard(id="c2", color=CardColor.GREEN, value=CardValue.THREE),
        ]
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)
        legal = find_legal_cards(hand, top_card)

        assert len(legal) == 0

    def test_all_cards_legal(self):
        """Test when all cards are legal."""
        hand = [
            HandCard(id="c1", color=CardColor.RED, value=CardValue.FIVE),
            HandCard(id="c2", color=CardColor.RED, value=CardValue.SEVEN),
            HandCard(id="c3", color=CardColor.RED, value=CardValue.NINE),
        ]
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)
        legal = find_legal_cards(hand, top_card)

        assert len(legal) == 3

    def test_empty_hand(self):
        """Test with empty hand."""
        hand = []
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)
        legal = find_legal_cards(hand, top_card)

        assert len(legal) == 0


class TestFindCardById:
    """Test find_card_by_id function."""

    def test_find_existing_card(self):
        """Test finding a card that exists."""
        hand = [
            HandCard(id="c1", color=CardColor.RED, value=CardValue.FIVE),
            HandCard(id="c2", color=CardColor.BLUE, value=CardValue.SKIP),
        ]
        card = find_card_by_id(hand, "c1")

        assert card is not None
        assert card.id == "c1"
        assert card.color == CardColor.RED

    def test_find_nonexistent_card(self):
        """Test finding a card that doesn't exist."""
        hand = [
            HandCard(id="c1", color=CardColor.RED, value=CardValue.FIVE),
        ]
        card = find_card_by_id(hand, "c999")

        assert card is None

    def test_empty_hand(self):
        """Test with empty hand."""
        hand = []
        card = find_card_by_id(hand, "c1")

        assert card is None


class TestValidatePlayCard:
    """Test validate_play_card function."""

    def test_valid_play(self):
        """Test valid card play."""
        hand = [
            HandCard(id="c1", color=CardColor.RED, value=CardValue.FIVE),
            HandCard(id="c2", color=CardColor.BLUE, value=CardValue.SKIP),
        ]
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)

        assert validate_play_card(hand, "c1", top_card) is True

    def test_invalid_play_wrong_card(self):
        """Test playing a card that doesn't match."""
        hand = [
            HandCard(id="c1", color=CardColor.RED, value=CardValue.FIVE),
            HandCard(id="c2", color=CardColor.BLUE, value=CardValue.SKIP),
        ]
        top_card = Card(color=CardColor.GREEN, value=CardValue.SEVEN)

        assert validate_play_card(hand, "c2", top_card) is False

    def test_invalid_play_card_not_in_hand(self):
        """Test playing a card not in hand."""
        hand = [
            HandCard(id="c1", color=CardColor.RED, value=CardValue.FIVE),
        ]
        top_card = Card(color=CardColor.RED, value=CardValue.SEVEN)

        assert validate_play_card(hand, "c999", top_card) is False


class TestGetCardPointValue:
    """Test get_card_point_value function."""

    def test_number_cards(self):
        """Test point values for number cards."""
        assert get_card_point_value(HandCard(id="c1", color=CardColor.RED, value=CardValue.ZERO)) == 0
        assert get_card_point_value(HandCard(id="c2", color=CardColor.RED, value=CardValue.FIVE)) == 5
        assert get_card_point_value(HandCard(id="c3", color=CardColor.RED, value=CardValue.NINE)) == 9

    def test_special_cards(self):
        """Test point values for special cards."""
        assert get_card_point_value(HandCard(id="c1", color=CardColor.RED, value=CardValue.SKIP)) == 10
        assert get_card_point_value(HandCard(id="c2", color=CardColor.BLUE, value=CardValue.DRAW_TWO)) == 10

    def test_with_card_model(self):
        """Test that function works with Card model too."""
        assert get_card_point_value(Card(color=CardColor.RED, value=CardValue.SEVEN)) == 7
        assert get_card_point_value(Card(color=CardColor.BLUE, value=CardValue.SKIP)) == 10


class TestCalculateHandValue:
    """Test calculate_hand_value function."""

    def test_mixed_hand(self):
        """Test calculating value of mixed hand."""
        hand = [
            HandCard(id="c1", color=CardColor.RED, value=CardValue.FIVE),
            HandCard(id="c2", color=CardColor.BLUE, value=CardValue.SKIP),
            HandCard(id="c3", color=CardColor.RED, value=CardValue.SEVEN),
        ]
        assert calculate_hand_value(hand) == 22

    def test_all_number_cards(self):
        """Test hand with only number cards."""
        hand = [
            HandCard(id="c1", color=CardColor.RED, value=CardValue.TWO),
            HandCard(id="c2", color=CardColor.BLUE, value=CardValue.THREE),
            HandCard(id="c3", color=CardColor.GREEN, value=CardValue.FOUR),
        ]
        assert calculate_hand_value(hand) == 9

    def test_all_special_cards(self):
        """Test hand with only special cards."""
        hand = [
            HandCard(id="c1", color=CardColor.RED, value=CardValue.SKIP),
            HandCard(id="c2", color=CardColor.BLUE, value=CardValue.DRAW_TWO),
        ]
        assert calculate_hand_value(hand) == 20

    def test_empty_hand(self):
        """Test empty hand."""
        hand = []
        assert calculate_hand_value(hand) == 0

    def test_hand_with_zeros(self):
        """Test hand containing zero cards."""
        hand = [
            HandCard(id="c1", color=CardColor.RED, value=CardValue.ZERO),
            HandCard(id="c2", color=CardColor.BLUE, value=CardValue.ZERO),
            HandCard(id="c3", color=CardColor.GREEN, value=CardValue.FIVE),
        ]
        assert calculate_hand_value(hand) == 5

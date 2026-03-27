"""
Game logic functions for UNO bot.

Handles card legality checking and move validation.
"""

from uno_bot_challenge.models import Card, CardValue, HandCard


def is_legal_play(hand_card: HandCard, top_card: Card) -> bool:
    """
    Check if a card from hand is legal to play on the current top card.

    A card is legal if it matches the top card by:
    - Color (card.color == top_card.color), OR
    - Value (card.value == top_card.value)

    Args:
        hand_card: The card from hand to check
        top_card: The current top card on the discard pile

    Returns:
        True if the card is legal to play, False otherwise

    Examples:
        >>> hand_card = HandCard(id="c1", color="red", value="5")
        >>> top_card = Card(color="red", value="7")
        >>> is_legal_play(hand_card, top_card)
        True

        >>> hand_card = HandCard(id="c2", color="blue", value="7")
        >>> top_card = Card(color="red", value="7")
        >>> is_legal_play(hand_card, top_card)
        True

        >>> hand_card = HandCard(id="c3", color="blue", value="5")
        >>> top_card = Card(color="red", value="7")
        >>> is_legal_play(hand_card, top_card)
        False
    """
    return hand_card.color == top_card.color or hand_card.value == top_card.value


def find_legal_cards(hand: list[HandCard], top_card: Card) -> list[HandCard]:
    """
    Find all legal cards that can be played from hand.

    Args:
        hand: List of cards in the player's hand
        top_card: The current top card on the discard pile

    Returns:
        List of cards from hand that are legal to play (may be empty)

    Examples:
        >>> hand = [
        ...     HandCard(id="c1", color="red", value="5"),
        ...     HandCard(id="c2", color="blue", value="skip"),
        ...     HandCard(id="c3", color="red", value="draw_two"),
        ... ]
        >>> top_card = Card(color="red", value="7")
        >>> legal = find_legal_cards(hand, top_card)
        >>> len(legal)
        2
        >>> legal[0].id
        'c1'
    """
    return [card for card in hand if is_legal_play(card, top_card)]


def find_card_by_id(hand: list[HandCard], card_id: str) -> HandCard | None:
    """
    Find a card in hand by its ID.

    Args:
        hand: List of cards in the player's hand
        card_id: The ID of the card to find

    Returns:
        The card if found, None otherwise

    Examples:
        >>> hand = [
        ...     HandCard(id="c1", color="red", value="5"),
        ...     HandCard(id="c2", color="blue", value="skip"),
        ... ]
        >>> card = find_card_by_id(hand, "c1")
        >>> card.color
        'red'
        >>> find_card_by_id(hand, "c999")
        None
    """
    for card in hand:
        if card.id == card_id:
            return card
    return None


def validate_play_card(hand: list[HandCard], card_id: str, top_card: Card) -> bool:
    """
    Validate that playing a specific card is legal.

    Checks both:
    1. The card exists in the hand
    2. The card is legal to play on the current top card

    Args:
        hand: List of cards in the player's hand
        card_id: The ID of the card to play
        top_card: The current top card on the discard pile

    Returns:
        True if the move is valid, False otherwise

    Examples:
        >>> hand = [
        ...     HandCard(id="c1", color="red", value="5"),
        ...     HandCard(id="c2", color="blue", value="skip"),
        ... ]
        >>> top_card = Card(color="red", value="7")
        >>> validate_play_card(hand, "c1", top_card)
        True
        >>> validate_play_card(hand, "c2", top_card)  # Wrong color and value
        False
        >>> validate_play_card(hand, "c999", top_card)  # Card not in hand
        False
    """
    card = find_card_by_id(hand, card_id)
    if card is None:
        return False
    return is_legal_play(card, top_card)


def get_card_point_value(card: HandCard | Card) -> int:
    """
    Get the penalty point value of a card.

    Point values:
    - Number cards (0-9): face value
    - Special cards (skip, draw_two): 10 points each

    Args:
        card: The card to evaluate

    Returns:
        The point value of the card

    Examples:
        >>> card = HandCard(id="c1", color="red", value="5")
        >>> get_card_point_value(card)
        5
        >>> card = HandCard(id="c2", color="blue", value="skip")
        >>> get_card_point_value(card)
        10
        >>> card = Card(color="green", value="0")
        >>> get_card_point_value(card)
        0
    """
    if card.value in [CardValue.SKIP, CardValue.DRAW_TWO]:
        return 10

    # Number cards: convert string to int
    return int(card.value)


def calculate_hand_value(hand: list[HandCard]) -> int:
    """
    Calculate the total penalty point value of a hand.

    Args:
        hand: List of cards in the hand

    Returns:
        Total point value of all cards in hand

    Examples:
        >>> hand = [
        ...     HandCard(id="c1", color="red", value="5"),
        ...     HandCard(id="c2", color="blue", value="skip"),
        ...     HandCard(id="c3", color="red", value="7"),
        ... ]
        >>> calculate_hand_value(hand)
        22
    """
    return sum(get_card_point_value(card) for card in hand)

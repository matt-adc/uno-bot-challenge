"""
Bot strategy implementation for UNO.

Contains decision-making logic for choosing which move to make.
"""

from uno_bot_challenge.game_logic import find_legal_cards, get_card_point_value
from uno_bot_challenge.models import DrawAction, HandCard, PlayCardAction, PlayResponse


def choose_move_mvp(hand: list[HandCard], top_card) -> PlayResponse:
    """
    MVP strategy: Play highest-value legal card, or draw if no legal cards.

    Strategy:
    1. Find all legal cards in hand
    2. If no legal cards exist, draw
    3. If legal cards exist, play the one with highest point value

    The rationale for playing high-value cards first:
    - Minimizes hand value if we lose the round (lower penalty points)
    - Gets rid of high-penalty cards (skip=10, draw_two=10, 9, 8, etc.)

    Args:
        hand: List of cards in the player's hand
        top_card: The current top card on the discard pile

    Returns:
        PlayResponse: Either PlayCardAction or DrawAction

    Examples:
        >>> hand = [
        ...     HandCard(id="c1", color="red", value="5"),
        ...     HandCard(id="c2", color="red", value="9"),
        ... ]
        >>> top_card = Card(color="red", value="7")
        >>> move = choose_move_mvp(hand, top_card)
        >>> move.action
        'play_card'
        >>> move.cardId
        'c2'  # Chose the 9 (higher value)
    """
    legal_cards = find_legal_cards(hand, top_card)

    # No legal cards - must draw
    if not legal_cards:
        return DrawAction(action="draw")

    # Play the highest-value legal card
    highest_value_card = max(legal_cards, key=get_card_point_value)
    return PlayCardAction(action="play_card", cardId=highest_value_card.id)

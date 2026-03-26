"""
Game logic for determining valid moves and selecting the best move strategy.
"""

from typing import List, Dict, Any, Optional, Tuple


class Card:
    """Represents a UNO card with an ID, color, and value."""
    
    def __init__(self, card_id: str, color: str, value: str):
        self.id = card_id
        self.color = color
        self.value = value
    
    def __repr__(self):
        return f"Card({self.color}/{self.value})"


def parse_card(card_data: Dict[str, str]) -> Card:
    """Parse a card from the request data."""
    return Card(
        card_id=card_data.get("id"),
        color=card_data.get("color"),
        value=card_data.get("value")
    )


def is_playable(card: Card, discard_top: Card) -> bool:
    """
    Check if a card can be legally played on the discard pile.
    
    A card is playable if:
    - It matches the color of the top card, OR
    - It matches the value of the top card
    """
    return card.color == discard_top.color or card.value == discard_top.value


def find_playable_cards(hand: List[Card], discard_top: Card) -> List[Card]:
    """Find all cards in hand that can be legally played."""
    return [card for card in hand if is_playable(card, discard_top)]


def select_move(hand: List[Card], discard_top: Card) -> Tuple[Optional[Card], bool]:
    """
    Select a move for the bot.
    
    Strategy (minimal viable bot):
    1. Look for playable cards
    2. Prefer special cards (Skip, Draw Two) - worth 10 points to get rid of
    3. Then prefer higher-value cards - worth more points if left in hand
    4. If no playable card, draw
    
    Returns:
        Tuple of (card_to_play, should_draw)
        - If card_to_play is not None: play that card
        - If should_draw is True: draw a card
    """
    playable_cards = find_playable_cards(hand, discard_top)
    
    if not playable_cards:
        # No playable cards, must draw
        return None, True
    
    # Strategy: prefer getting rid of high-value cards
    # Priority: special cards (10 pts) > high numbers (8-9) > lower numbers
    
    special_cards = [c for c in playable_cards if c.value in ["skip", "draw_two"]]
    if special_cards:
        return special_cards[0], False
    
    # Otherwise, prioritize high-value cards to get them off our hand
    def card_priority(card: Card) -> int:
        """Return priority score (higher = play first)."""
        try:
            # Number cards: higher values have higher priority
            return int(card.value)
        except ValueError:
            # Special cards already handled above
            return 0
    
    best_card = max(playable_cards, key=card_priority)
    return best_card, False


def validate_and_select_move(
    hand: List[Dict[str, str]],
    discard_top: Dict[str, str],
    preferred_card_id: Optional[str] = None
) -> Tuple[str, str]:
    """
    Validate a preferred card or select a safe move.
    
    Returns:
        Tuple of (action_type, target_id_or_empty)
        - action_type: "play_card" or "draw_card"
        - target_id_or_empty: card ID if playing, empty string if drawing
    """
    # Parse input
    hand_cards = [parse_card(c) for c in hand]
    discard_card = parse_card(discard_top)
    
    # If a preferred card is specified, check if it's valid
    if preferred_card_id:
        for card in hand_cards:
            if card.id == preferred_card_id and is_playable(card, discard_card):
                return "play_card", preferred_card_id
    
    # Otherwise use the selection strategy
    card_to_play, should_draw = select_move(hand_cards, discard_card)
    
    if should_draw:
        return "draw_card", ""
    else:
        return "play_card", card_to_play.id

"""
Game state tracking for UNO bot.

Tracks game history from /event notifications to inform strategy decisions.
State is stored in-memory keyed by gameId and reset on bot restart.
"""

import logging
from dataclasses import dataclass, field
from typing import Optional

from uno_bot_challenge.models import Card, CardColor, CardValue

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Deck composition (no wild cards in this simplified UNO variant)
# Per color: one 0, two each of 1-9, two skips, two draw_twos = 23 cards/color
# Total: 4 × 23 = 92 cards
# ---------------------------------------------------------------------------
DECK_COMPOSITION: list[tuple[CardColor, CardValue]] = []
for _color in CardColor:
    DECK_COMPOSITION.append((_color, CardValue.ZERO))
    for _value in [
        CardValue.ONE, CardValue.TWO, CardValue.THREE, CardValue.FOUR,
        CardValue.FIVE, CardValue.SIX, CardValue.SEVEN, CardValue.EIGHT,
        CardValue.NINE, CardValue.SKIP, CardValue.DRAW_TWO,
    ]:
        DECK_COMPOSITION.append((_color, _value))
        DECK_COMPOSITION.append((_color, _value))


@dataclass
class RoundState:
    """State tracked for a single round."""

    round_id: str
    round_number: int
    turn_order: list[str] = field(default_factory=list)  # player IDs in play order
    opponent_card_counts: dict[str, int] = field(default_factory=dict)  # playerId -> count
    cards_played: list[Card] = field(default_factory=list)  # all cards played (from events)


@dataclass
class GameState:
    """State tracked for an entire game session."""

    game_id: str
    our_player_id: Optional[str] = None
    all_player_ids: list[str] = field(default_factory=list)
    total_rounds: int = 10
    cumulative_scores: dict[str, int] = field(default_factory=dict)  # playerId -> score
    current_round: Optional[RoundState] = None

    # ------------------------------------------------------------------
    # Score helpers
    # ------------------------------------------------------------------

    def get_our_cumulative_score(self) -> int:
        if self.our_player_id:
            return self.cumulative_scores.get(self.our_player_id, 0)
        return 0

    def get_avg_opponent_score(self) -> float:
        opponent_ids = [p for p in self.all_player_ids if p != self.our_player_id]
        if not opponent_ids:
            return 0.0
        return sum(self.cumulative_scores.get(pid, 0) for pid in opponent_ids) / len(opponent_ids)

    def is_behind_in_score(self) -> bool:
        """True when we have a higher cumulative score than average opponent (higher = worse)."""
        our_score = self.get_our_cumulative_score()
        avg = self.get_avg_opponent_score()
        # Only consider "behind" if we have meaningful data (at least one round played)
        return our_score > 0 and our_score > avg

    # ------------------------------------------------------------------
    # Turn-order helpers
    # ------------------------------------------------------------------

    def get_next_player_id(self) -> Optional[str]:
        """Return the player ID of whoever acts immediately after us."""
        if not self.current_round or not self.our_player_id:
            return None
        order = self.current_round.turn_order
        if self.our_player_id not in order:
            return None
        idx = order.index(self.our_player_id)
        return order[(idx + 1) % len(order)]

    def get_next_player_card_count(self) -> Optional[int]:
        """Return how many cards the player after us currently holds."""
        if not self.current_round:
            return None
        next_pid = self.get_next_player_id()
        if next_pid:
            return self.current_round.opponent_card_counts.get(next_pid)
        return None

    # ------------------------------------------------------------------
    # Card-counting helpers
    # ------------------------------------------------------------------

    def get_remaining_deck_counts(self) -> dict[tuple[CardColor, CardValue], int]:
        """
        Estimate counts of each (color, value) pair still in the deck.

        Subtracts cards seen in card_played events from the full deck.
        Does NOT account for cards in hands (unknown), so treat as an upper bound.
        """
        counts: dict[tuple[CardColor, CardValue], int] = {}
        for key in DECK_COMPOSITION:
            counts[key] = counts.get(key, 0) + 1

        if self.current_round:
            for card in self.current_round.cards_played:
                key = (card.color, card.value)
                if counts.get(key, 0) > 0:
                    counts[key] -= 1

        return counts

    # ------------------------------------------------------------------
    # Mutation helpers called from /play and /event handlers
    # ------------------------------------------------------------------

    def update_from_play_request(self, player_id: str, opponents) -> None:
        """
        Sync state from a /play request.

        The /play request gives us the freshest card counts for all opponents,
        and tells us which player we are.
        """
        self.our_player_id = player_id
        if player_id not in self.all_player_ids and self.all_player_ids:
            pass  # already set from session_started
        elif not self.all_player_ids:
            # Fallback: populate from play request if session_started wasn't received
            self.all_player_ids = [player_id] + [o.playerId for o in opponents]

        if self.current_round:
            for opp in opponents:
                self.current_round.opponent_card_counts[opp.playerId] = opp.cardCount


# ---------------------------------------------------------------------------
# Global in-memory store
# ---------------------------------------------------------------------------

_game_states: dict[str, GameState] = {}


def get_or_create_game_state(game_id: str) -> GameState:
    if game_id not in _game_states:
        _game_states[game_id] = GameState(game_id=game_id)
    return _game_states[game_id]


# ---------------------------------------------------------------------------
# Event handlers
# ---------------------------------------------------------------------------

def handle_session_started(event_data: dict) -> None:
    game_id = event_data["gameId"]
    payload = event_data.get("payload", {})
    state = get_or_create_game_state(game_id)
    state.total_rounds = payload.get("totalRounds", 10)
    players = payload.get("players", [])
    state.all_player_ids = [p["playerId"] for p in players]
    logger.info(f"[{game_id}] Session started: players={state.all_player_ids}")


def handle_round_started(event_data: dict) -> None:
    game_id = event_data["gameId"]
    round_id = event_data["roundId"]
    payload = event_data.get("payload", {})
    state = get_or_create_game_state(game_id)

    players = payload.get("players", [])
    state.current_round = RoundState(
        round_id=round_id,
        round_number=payload.get("roundNumber", 1),
        turn_order=[p["playerId"] for p in players],
        opponent_card_counts={p["playerId"]: p["cardCount"] for p in players},
    )
    logger.info(
        f"[{game_id}] Round {state.current_round.round_number} started: "
        f"turn_order={state.current_round.turn_order}"
    )


def handle_card_played(event_data: dict) -> None:
    game_id = event_data["gameId"]
    payload = event_data.get("payload", {})
    state = get_or_create_game_state(game_id)

    if not state.current_round:
        return

    player_id = payload.get("playerId")
    remaining = payload.get("remainingCardCount")
    if player_id is not None and remaining is not None:
        state.current_round.opponent_card_counts[player_id] = remaining

    card_data = payload.get("card", {})
    if card_data:
        try:
            card = Card(color=card_data["color"], value=card_data["value"])
            state.current_round.cards_played.append(card)
        except Exception:
            pass  # Malformed card data — skip silently


def handle_card_drawn(event_data: dict) -> None:
    game_id = event_data["gameId"]
    payload = event_data.get("payload", {})
    state = get_or_create_game_state(game_id)

    if not state.current_round:
        return

    player_id = payload.get("playerId")
    new_count = payload.get("newCardCount")
    if player_id is not None and new_count is not None:
        state.current_round.opponent_card_counts[player_id] = new_count


def handle_round_ended(event_data: dict) -> None:
    game_id = event_data["gameId"]
    payload = event_data.get("payload", {})
    state = get_or_create_game_state(game_id)

    for score_info in payload.get("scores", []):
        player_id = score_info.get("playerId")
        cumulative = score_info.get("cumulativeScore", 0)
        if player_id:
            state.cumulative_scores[player_id] = cumulative

    logger.info(f"[{game_id}] Round ended: cumulative_scores={state.cumulative_scores}")


def handle_event(event_data: dict) -> None:
    """Dispatch an event dict to the appropriate handler."""
    event_type = event_data.get("event")
    try:
        if event_type == "session_started":
            handle_session_started(event_data)
        elif event_type == "round_started":
            handle_round_started(event_data)
        elif event_type == "card_played":
            handle_card_played(event_data)
        elif event_type == "card_drawn":
            handle_card_drawn(event_data)
        elif event_type == "round_ended":
            handle_round_ended(event_data)
        # player_skipped, penalty_applied, session_ended: no state update needed
    except Exception as e:
        logger.error(f"Error handling event '{event_type}': {e}", exc_info=True)

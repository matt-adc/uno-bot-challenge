"""
Pydantic models for UNO Bot Challenge API.

These models define the request and response schemas for the /play and /event endpoints,
matching the OpenAPI specification exactly.
"""

from enum import Enum
from typing import Literal, Union

from pydantic import BaseModel, Field


# ============================================================================
# Enums for card properties
# ============================================================================


class CardColor(str, Enum):
    """The colour of a card."""

    RED = "red"
    BLUE = "blue"
    GREEN = "green"
    YELLOW = "yellow"


class CardValue(str, Enum):
    """
    The value of a card.
    Number cards are represented as strings ("0"-"9").
    Special cards are "skip" and "draw_two".
    """

    ZERO = "0"
    ONE = "1"
    TWO = "2"
    THREE = "3"
    FOUR = "4"
    FIVE = "5"
    SIX = "6"
    SEVEN = "7"
    EIGHT = "8"
    NINE = "9"
    SKIP = "skip"
    DRAW_TWO = "draw_two"


# ============================================================================
# Card models
# ============================================================================


class Card(BaseModel):
    """
    A card without an instance identifier.
    Used for the top of the discard pile and in event payloads.
    """

    color: CardColor
    value: CardValue


class HandCard(BaseModel):
    """
    A card in your hand.
    Includes a unique instance `id` that you must reference when playing the card.
    """

    id: str
    color: CardColor
    value: CardValue


# ============================================================================
# /play endpoint models
# ============================================================================


class Opponent(BaseModel):
    """Public information about another player at the table."""

    playerId: str = Field(..., description="Identifier of the opponent")
    cardCount: int = Field(..., ge=0, description="Number of cards in opponent's hand")


class PlayRequest(BaseModel):
    """
    The game state sent to your bot on its turn.
    Contains everything needed to determine which moves are legal.
    """

    gameId: str = Field(..., description="Unique identifier for the current game session")
    roundId: str = Field(..., description="Unique identifier for the current round")
    playerId: str = Field(..., description="Your bot's identifier in this game")
    hand: list[HandCard] = Field(
        ..., description="The cards currently in your hand at the start of this turn"
    )
    topCard: Card = Field(
        ...,
        description="The card currently on top of the discard pile. "
        "A legal play must match this card's color or value.",
    )
    opponents: list[Opponent] = Field(
        ..., description="Public information about the other players at the table"
    )


class PlayCardAction(BaseModel):
    """Play a specific card from your hand."""

    action: Literal["play_card"]
    cardId: str = Field(
        ...,
        description="The `id` of the card you want to play. "
        "Must be present in your hand and legal to play.",
    )


class DrawAction(BaseModel):
    """
    Draw a card instead of playing.
    Always legal, even when you hold playable cards.
    Your turn ends immediately after drawing.
    """

    action: Literal["draw"]


# Union type for PlayResponse
PlayResponse = Union[PlayCardAction, DrawAction]


# ============================================================================
# /event endpoint models
# ============================================================================


# --- Session-level events (roundId is always null) ---


class SessionStartedPayload(BaseModel):
    """Payload for session_started event."""

    players: list[dict[str, str]] = Field(
        ..., description="All players participating in this session"
    )
    totalRounds: int = Field(..., description="The number of rounds that will be played")


class SessionStartedEvent(BaseModel):
    """Fired once at the beginning of the game session, before any rounds begin."""

    gameId: str
    roundId: None = Field(None, description="Always null for session-level events")
    event: Literal["session_started"]
    payload: SessionStartedPayload


class SessionEndedPayload(BaseModel):
    """Payload for session_ended event."""

    class FinalStanding(BaseModel):
        """Individual player's final standing."""

        playerId: str
        totalScore: int = Field(
            ..., description="Cumulative penalty points across all rounds. Lower is better."
        )
        rank: int = Field(..., ge=1, description="Final rank (1 = winner)")

    finalStandings: list[FinalStanding] = Field(
        ...,
        description="One entry per player, sorted by rank ascending (rank 1 = winner)",
    )


class SessionEndedEvent(BaseModel):
    """Fired once after all rounds are complete. Contains the final standings."""

    gameId: str
    roundId: None = Field(None, description="Always null for session-level events")
    event: Literal["session_ended"]
    payload: SessionEndedPayload


# --- Round/turn-level events (roundId is always a non-null string) ---


class RoundStartedPayload(BaseModel):
    """Payload for round_started event."""

    class PlayerInfo(BaseModel):
        """Player information at round start."""

        playerId: str
        cardCount: int = Field(..., ge=0, description="Number of cards in starting hand")

    roundNumber: int = Field(..., ge=1, description="The current round number, starting at 1")
    players: list[PlayerInfo] = Field(
        ...,
        description="All players in this round, in turn order. "
        "The first entry acts first. Turn order is randomised each round.",
    )
    topCard: Card = Field(
        ..., description="The card placed face-up to start the discard pile"
    )


class RoundStartedEvent(BaseModel):
    """
    Fired at the beginning of each round.
    Players are listed in turn order for this round.
    """

    gameId: str
    roundId: str = Field(..., description="Identifier for the current round")
    event: Literal["round_started"]
    payload: RoundStartedPayload


class RoundEndedPayload(BaseModel):
    """Payload for round_ended event."""

    class ScoreInfo(BaseModel):
        """Individual player's score for the round."""

        playerId: str
        roundScore: int = Field(
            ..., ge=0, description="Penalty points earned this round (0 for the winner)"
        )
        cumulativeScore: int = Field(
            ..., ge=0, description="Total penalty points across all rounds so far"
        )

    roundNumber: int = Field(..., ge=1, description="The round that just ended")
    winner: str = Field(..., description="The playerId of the player who went out")
    scores: list[ScoreInfo] = Field(
        ..., description="One entry per player with round and cumulative scores"
    )


class RoundEndedEvent(BaseModel):
    """
    Fired when a player goes out, ending the round.
    Includes per-round and cumulative scores.
    """

    gameId: str
    roundId: str
    event: Literal["round_ended"]
    payload: RoundEndedPayload


class CardPlayedPayload(BaseModel):
    """Payload for card_played event."""

    playerId: str = Field(..., description="The player who played the card")
    card: Card = Field(..., description="The card that was played")
    newTopCard: Card = Field(
        ..., description="The new top of the discard pile after this play"
    )
    remainingCardCount: int = Field(
        ..., ge=0, description="Number of cards remaining in the player's hand after playing"
    )


class CardPlayedEvent(BaseModel):
    """Fired when a player plays a card from their hand."""

    gameId: str
    roundId: str
    event: Literal["card_played"]
    payload: CardPlayedPayload


class CardDrawnPayload(BaseModel):
    """Payload for card_drawn event."""

    class DrawReason(str, Enum):
        """Reason why cards were drawn."""

        VOLUNTARY = "voluntary"
        DRAW_TWO = "draw_two"
        PENALTY = "penalty"

    playerId: str = Field(..., description="The player who drew cards")
    cardCount: Literal[1, 2] = Field(..., description="Number of cards drawn in this event")
    reason: DrawReason = Field(
        ...,
        description="Why the cards were drawn: voluntary (player chose), "
        "draw_two (forced by Draw Two card), or penalty (invalid move)",
    )
    newCardCount: int = Field(
        ..., ge=0, description="Total number of cards in the player's hand after drawing"
    )


class CardDrawnEvent(BaseModel):
    """Fired when a player draws one or more cards, for any reason."""

    gameId: str
    roundId: str
    event: Literal["card_drawn"]
    payload: CardDrawnPayload


class PlayerSkippedPayload(BaseModel):
    """Payload for player_skipped event."""

    class SkipCause(str, Enum):
        """Reason why player was skipped."""

        SKIP_CARD = "skip_card"
        DRAW_TWO = "draw_two"

    playerId: str = Field(..., description="The player whose turn was skipped")
    cause: SkipCause = Field(
        ...,
        description="The reason the player was skipped: "
        "skip_card (Skip card played) or draw_two (Draw Two card played)",
    )


class PlayerSkippedEvent(BaseModel):
    """Fired when a player's turn is skipped as the result of a special card effect."""

    gameId: str
    roundId: str
    event: Literal["player_skipped"]
    payload: PlayerSkippedPayload


class PenaltyAppliedPayload(BaseModel):
    """Payload for penalty_applied event."""

    playerId: str = Field(..., description="The player who received the penalty")
    penaltyPoints: Literal[10] = Field(
        ..., description="The number of penalty points applied. Currently always 10."
    )
    reason: Literal["invalid_move"] = Field(
        ..., description="The reason for the penalty. Currently always 'invalid_move'."
    )


class PenaltyAppliedEvent(BaseModel):
    """Fired when a player receives a +10 penalty for an invalid move."""

    gameId: str
    roundId: str
    event: Literal["penalty_applied"]
    payload: PenaltyAppliedPayload


# Union type for all events
AnyEvent = Union[
    SessionStartedEvent,
    SessionEndedEvent,
    RoundStartedEvent,
    RoundEndedEvent,
    CardPlayedEvent,
    CardDrawnEvent,
    PlayerSkippedEvent,
    PenaltyAppliedEvent,
]

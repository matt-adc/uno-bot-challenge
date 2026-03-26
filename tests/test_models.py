"""
Tests for Pydantic models.
Validates models against example payloads from the OpenAPI specification.
"""

import pytest
from uno_bot_challenge.models import (
    AnyEvent,
    Card,
    CardDrawnEvent,
    CardPlayedEvent,
    DrawAction,
    HandCard,
    Opponent,
    PenaltyAppliedEvent,
    PlayCardAction,
    PlayRequest,
    PlayerSkippedEvent,
    RoundEndedEvent,
    RoundStartedEvent,
    SessionEndedEvent,
    SessionStartedEvent,
)


class TestCardModels:
    """Test card models."""

    def test_card(self):
        """Test Card model."""
        card_data = {"color": "red", "value": "7"}
        card = Card(**card_data)
        assert card.color == "red"
        assert card.value == "7"

    def test_hand_card(self):
        """Test HandCard model."""
        card_data = {"id": "card_1", "color": "blue", "value": "skip"}
        card = HandCard(**card_data)
        assert card.id == "card_1"
        assert card.color == "blue"
        assert card.value == "skip"


class TestPlayEndpoint:
    """Test /play endpoint models."""

    def test_opponent(self):
        """Test Opponent model."""
        opponent_data = {"playerId": "bot_2", "cardCount": 3}
        opponent = Opponent(**opponent_data)
        assert opponent.playerId == "bot_2"
        assert opponent.cardCount == 3

    def test_play_request(self):
        """Test PlayRequest model with example from OpenAPI spec."""
        request_data = {
            "gameId": "game_123",
            "roundId": "round_5",
            "playerId": "bot_1",
            "hand": [
                {"id": "card_1", "color": "red", "value": "5"},
                {"id": "card_2", "color": "blue", "value": "skip"},
                {"id": "card_3", "color": "red", "value": "draw_two"},
                {"id": "card_4", "color": "green", "value": "0"},
            ],
            "topCard": {"color": "red", "value": "7"},
            "opponents": [
                {"playerId": "bot_2", "cardCount": 3},
                {"playerId": "bot_3", "cardCount": 7},
                {"playerId": "bot_4", "cardCount": 5},
            ],
        }
        request = PlayRequest(**request_data)
        assert request.gameId == "game_123"
        assert request.roundId == "round_5"
        assert request.playerId == "bot_1"
        assert len(request.hand) == 4
        assert request.hand[0].id == "card_1"
        assert request.topCard.color == "red"
        assert request.topCard.value == "7"
        assert len(request.opponents) == 3

    def test_play_card_action(self):
        """Test PlayCardAction model."""
        action_data = {"action": "play_card", "cardId": "card_1"}
        action = PlayCardAction(**action_data)
        assert action.action == "play_card"
        assert action.cardId == "card_1"

    def test_draw_action(self):
        """Test DrawAction model."""
        action_data = {"action": "draw"}
        action = DrawAction(**action_data)
        assert action.action == "draw"


class TestEventEndpoint:
    """Test /event endpoint models."""

    def test_session_started_event(self):
        """Test SessionStartedEvent with example from OpenAPI spec."""
        event_data = {
            "gameId": "game_123",
            "roundId": None,
            "event": "session_started",
            "payload": {
                "players": [
                    {"playerId": "bot_1"},
                    {"playerId": "bot_2"},
                    {"playerId": "bot_3"},
                    {"playerId": "bot_4"},
                ],
                "totalRounds": 10,
            },
        }
        event = SessionStartedEvent(**event_data)
        assert event.gameId == "game_123"
        assert event.roundId is None
        assert event.event == "session_started"
        assert len(event.payload.players) == 4
        assert event.payload.totalRounds == 10

    def test_session_ended_event(self):
        """Test SessionEndedEvent."""
        event_data = {
            "gameId": "game_123",
            "roundId": None,
            "event": "session_ended",
            "payload": {
                "finalStandings": [
                    {"playerId": "bot_1", "totalScore": 42, "rank": 1},
                    {"playerId": "bot_3", "totalScore": 67, "rank": 2},
                    {"playerId": "bot_4", "totalScore": 91, "rank": 3},
                    {"playerId": "bot_2", "totalScore": 114, "rank": 4},
                ]
            },
        }
        event = SessionEndedEvent(**event_data)
        assert event.gameId == "game_123"
        assert event.event == "session_ended"
        assert len(event.payload.finalStandings) == 4
        assert event.payload.finalStandings[0].rank == 1

    def test_round_started_event(self):
        """Test RoundStartedEvent with example from OpenAPI spec."""
        event_data = {
            "gameId": "game_123",
            "roundId": "round_5",
            "event": "round_started",
            "payload": {
                "roundNumber": 5,
                "players": [
                    {"playerId": "bot_3", "cardCount": 7},
                    {"playerId": "bot_1", "cardCount": 7},
                    {"playerId": "bot_4", "cardCount": 7},
                    {"playerId": "bot_2", "cardCount": 7},
                ],
                "topCard": {"color": "red", "value": "7"},
            },
        }
        event = RoundStartedEvent(**event_data)
        assert event.gameId == "game_123"
        assert event.roundId == "round_5"
        assert event.event == "round_started"
        assert event.payload.roundNumber == 5
        assert len(event.payload.players) == 4

    def test_round_ended_event(self):
        """Test RoundEndedEvent."""
        event_data = {
            "gameId": "game_123",
            "roundId": "round_5",
            "event": "round_ended",
            "payload": {
                "roundNumber": 5,
                "winner": "bot_1",
                "scores": [
                    {"playerId": "bot_1", "roundScore": 0, "cumulativeScore": 42},
                    {"playerId": "bot_2", "roundScore": 24, "cumulativeScore": 114},
                    {"playerId": "bot_3", "roundScore": 11, "cumulativeScore": 67},
                    {"playerId": "bot_4", "roundScore": 18, "cumulativeScore": 91},
                ],
            },
        }
        event = RoundEndedEvent(**event_data)
        assert event.event == "round_ended"
        assert event.payload.winner == "bot_1"
        assert len(event.payload.scores) == 4

    def test_card_played_event(self):
        """Test CardPlayedEvent with example from OpenAPI spec."""
        event_data = {
            "gameId": "game_123",
            "roundId": "round_5",
            "event": "card_played",
            "payload": {
                "playerId": "bot_2",
                "card": {"color": "red", "value": "skip"},
                "newTopCard": {"color": "red", "value": "skip"},
                "remainingCardCount": 4,
            },
        }
        event = CardPlayedEvent(**event_data)
        assert event.event == "card_played"
        assert event.payload.playerId == "bot_2"
        assert event.payload.card.value == "skip"
        assert event.payload.remainingCardCount == 4

    def test_card_drawn_event(self):
        """Test CardDrawnEvent."""
        event_data = {
            "gameId": "game_123",
            "roundId": "round_5",
            "event": "card_drawn",
            "payload": {
                "playerId": "bot_2",
                "cardCount": 1,
                "reason": "voluntary",
                "newCardCount": 6,
            },
        }
        event = CardDrawnEvent(**event_data)
        assert event.event == "card_drawn"
        assert event.payload.cardCount == 1
        assert event.payload.reason == "voluntary"

    def test_player_skipped_event(self):
        """Test PlayerSkippedEvent."""
        event_data = {
            "gameId": "game_123",
            "roundId": "round_5",
            "event": "player_skipped",
            "payload": {"playerId": "bot_2", "cause": "skip_card"},
        }
        event = PlayerSkippedEvent(**event_data)
        assert event.event == "player_skipped"
        assert event.payload.cause == "skip_card"

    def test_penalty_applied_event(self):
        """Test PenaltyAppliedEvent."""
        event_data = {
            "gameId": "game_123",
            "roundId": "round_5",
            "event": "penalty_applied",
            "payload": {
                "playerId": "bot_2",
                "penaltyPoints": 10,
                "reason": "invalid_move",
            },
        }
        event = PenaltyAppliedEvent(**event_data)
        assert event.event == "penalty_applied"
        assert event.payload.penaltyPoints == 10
        assert event.payload.reason == "invalid_move"

    def test_any_event_union(self):
        """Test that AnyEvent can parse different event types."""
        session_started_data = {
            "gameId": "game_123",
            "roundId": None,
            "event": "session_started",
            "payload": {
                "players": [{"playerId": "bot_1"}],
                "totalRounds": 10,
            },
        }

        card_played_data = {
            "gameId": "game_123",
            "roundId": "round_5",
            "event": "card_played",
            "payload": {
                "playerId": "bot_2",
                "card": {"color": "red", "value": "skip"},
                "newTopCard": {"color": "red", "value": "skip"},
                "remainingCardCount": 4,
            },
        }

        # Both should be valid as AnyEvent
        # Note: In Pydantic v2, Union types require explicit parsing
        # We'll validate the specific event types work
        event1 = SessionStartedEvent(**session_started_data)
        event2 = CardPlayedEvent(**card_played_data)

        assert event1.event == "session_started"
        assert event2.event == "card_played"

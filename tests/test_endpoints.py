"""
Integration tests for FastAPI endpoints.
"""

import pytest
from fastapi.testclient import TestClient
from uno_bot_challenge.main import app

client = TestClient(app)


class TestHealthCheck:
    """Test health check endpoint."""

    def test_health_check(self):
        """Test GET / returns status ok."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"


class TestPlayEndpoint:
    """Test /play endpoint."""

    def test_play_with_legal_cards(self):
        """Test /play returns valid play_card action."""
        request_data = {
            "gameId": "game_123",
            "roundId": "round_5",
            "playerId": "bot_1",
            "hand": [
                {"id": "card_1", "color": "red", "value": "5"},
                {"id": "card_2", "color": "blue", "value": "skip"},
                {"id": "card_3", "color": "red", "value": "draw_two"},
            ],
            "topCard": {"color": "red", "value": "7"},
            "opponents": [
                {"playerId": "bot_2", "cardCount": 3},
                {"playerId": "bot_3", "cardCount": 7},
            ],
        }

        response = client.post("/play", json=request_data)

        assert response.status_code == 200
        data = response.json()
        assert data["action"] == "play_card"
        assert "cardId" in data
        # Should play draw_two (10 points) as it's highest value
        assert data["cardId"] == "card_3"

    def test_play_with_no_legal_cards(self):
        """Test /play returns draw action when no legal cards."""
        request_data = {
            "gameId": "game_123",
            "roundId": "round_5",
            "playerId": "bot_1",
            "hand": [
                {"id": "card_1", "color": "blue", "value": "5"},
                {"id": "card_2", "color": "green", "value": "3"},
            ],
            "topCard": {"color": "red", "value": "7"},
            "opponents": [
                {"playerId": "bot_2", "cardCount": 3},
            ],
        }

        response = client.post("/play", json=request_data)

        assert response.status_code == 200
        data = response.json()
        assert data["action"] == "draw"

    def test_play_with_example_from_spec(self):
        """Test /play with example from OpenAPI spec."""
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

        response = client.post("/play", json=request_data)

        assert response.status_code == 200
        data = response.json()
        assert data["action"] == "play_card"
        # Should play draw_two (card_3) as highest value legal card
        assert data["cardId"] == "card_3"

    def test_play_with_malformed_request(self):
        """Test /play handles malformed request gracefully."""
        request_data = {
            "gameId": "game_123",
            # Missing required fields
        }

        response = client.post("/play", json=request_data)

        # Should return 422 for validation error
        assert response.status_code == 422

    def test_play_chooses_highest_value(self):
        """Test that strategy chooses highest value card."""
        request_data = {
            "gameId": "game_123",
            "roundId": "round_1",
            "playerId": "bot_1",
            "hand": [
                {"id": "card_1", "color": "red", "value": "2"},
                {"id": "card_2", "color": "red", "value": "9"},
                {"id": "card_3", "color": "red", "value": "5"},
            ],
            "topCard": {"color": "red", "value": "7"},
            "opponents": [],
        }

        response = client.post("/play", json=request_data)

        assert response.status_code == 200
        data = response.json()
        assert data["action"] == "play_card"
        assert data["cardId"] == "card_2"  # The 9


class TestEventEndpoint:
    """Test /event endpoint."""

    def test_event_session_started(self):
        """Test /event accepts session_started event."""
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

        response = client.post("/event", json=event_data)

        assert response.status_code == 200
        data = response.json()
        assert data == {}  # No-op returns empty dict

    def test_event_card_played(self):
        """Test /event accepts card_played event."""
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

        response = client.post("/event", json=event_data)

        assert response.status_code == 200
        data = response.json()
        assert data == {}

    def test_event_round_ended(self):
        """Test /event accepts round_ended event."""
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
                ],
            },
        }

        response = client.post("/event", json=event_data)

        assert response.status_code == 200
        data = response.json()
        assert data == {}

    def test_event_with_malformed_data(self):
        """Test /event handles malformed data gracefully."""
        event_data = {
            "invalid": "data",
        }

        response = client.post("/event", json=event_data)

        # Should still return 200 (no-op implementation)
        assert response.status_code == 200

    def test_event_with_empty_body(self):
        """Test /event handles empty body gracefully."""
        response = client.post("/event", json={})

        # Should still return 200
        assert response.status_code == 200


class TestErrorHandling:
    """Test error handling and robustness."""

    def test_invalid_json(self):
        """Test endpoints handle invalid JSON."""
        response = client.post(
            "/play",
            data="not valid json",
            headers={"Content-Type": "application/json"},
        )

        # FastAPI returns 422 for invalid JSON
        assert response.status_code == 422

    def test_404_for_unknown_endpoint(self):
        """Test 404 for unknown endpoints."""
        response = client.get("/unknown")
        assert response.status_code == 404

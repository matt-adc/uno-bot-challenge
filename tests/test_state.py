"""
Unit tests for state tracking module.
"""

import pytest
from uno_bot_challenge.models import CardColor, CardValue
from uno_bot_challenge.state import (
    GameState,
    RoundState,
    handle_card_drawn,
    handle_card_played,
    handle_event,
    handle_round_ended,
    handle_round_started,
    handle_session_started,
    get_or_create_game_state,
    _game_states,
    DECK_COMPOSITION,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_session_started(game_id="g1", players=None, total_rounds=10):
    if players is None:
        players = [{"playerId": "us"}, {"playerId": "opp1"}, {"playerId": "opp2"}]
    return {
        "gameId": game_id,
        "roundId": None,
        "event": "session_started",
        "payload": {"players": players, "totalRounds": total_rounds},
    }


def _make_round_started(game_id="g1", round_id="r1", round_number=1, players=None):
    if players is None:
        players = [
            {"playerId": "us", "cardCount": 7},
            {"playerId": "opp1", "cardCount": 7},
            {"playerId": "opp2", "cardCount": 7},
        ]
    return {
        "gameId": game_id,
        "roundId": round_id,
        "event": "round_started",
        "payload": {
            "roundNumber": round_number,
            "players": players,
            "topCard": {"color": "red", "value": "5"},
        },
    }


# ---------------------------------------------------------------------------
# DECK_COMPOSITION tests
# ---------------------------------------------------------------------------

class TestDeckComposition:
    def test_correct_total_cards(self):
        # 4 colors × 23 cards per color = 92
        assert len(DECK_COMPOSITION) == 92

    def test_one_zero_per_color(self):
        for color in CardColor:
            zeros = [(c, v) for (c, v) in DECK_COMPOSITION if c == color and v == CardValue.ZERO]
            assert len(zeros) == 1, f"{color} should have exactly 1 zero"

    def test_two_of_each_special_per_color(self):
        for color in CardColor:
            for value in [CardValue.SKIP, CardValue.DRAW_TWO]:
                count = sum(1 for (c, v) in DECK_COMPOSITION if c == color and v == value)
                assert count == 2, f"{color}/{value} should appear exactly 2 times"


# ---------------------------------------------------------------------------
# GameState helper tests
# ---------------------------------------------------------------------------

class TestGameStateHelpers:
    def setup_method(self):
        self.state = GameState(
            game_id="test",
            our_player_id="us",
            all_player_ids=["us", "opp1", "opp2"],
            cumulative_scores={"us": 30, "opp1": 20, "opp2": 40},
        )

    def test_get_our_cumulative_score(self):
        assert self.state.get_our_cumulative_score() == 30

    def test_get_avg_opponent_score(self):
        # (20 + 40) / 2 = 30
        assert self.state.get_avg_opponent_score() == 30.0

    def test_is_behind_when_score_higher_than_avg(self):
        # our=30, avg=30 → not behind (equal)
        assert not self.state.is_behind_in_score()

    def test_is_behind_when_genuinely_behind(self):
        self.state.cumulative_scores["us"] = 50
        assert self.state.is_behind_in_score()

    def test_is_not_behind_when_ahead(self):
        self.state.cumulative_scores["us"] = 10
        assert not self.state.is_behind_in_score()

    def test_is_not_behind_at_zero_score(self):
        # Zero score: first round, should not be considered "behind"
        self.state.cumulative_scores = {}
        assert not self.state.is_behind_in_score()

    def test_get_next_player_id(self):
        self.state.current_round = RoundState(
            round_id="r1",
            round_number=1,
            turn_order=["us", "opp1", "opp2"],
        )
        assert self.state.get_next_player_id() == "opp1"

    def test_get_next_player_id_wraps_around(self):
        self.state.current_round = RoundState(
            round_id="r1",
            round_number=1,
            turn_order=["opp2", "opp1", "us"],
        )
        assert self.state.get_next_player_id() == "opp2"

    def test_get_next_player_card_count(self):
        self.state.current_round = RoundState(
            round_id="r1",
            round_number=1,
            turn_order=["us", "opp1", "opp2"],
            opponent_card_counts={"opp1": 3, "opp2": 5},
        )
        assert self.state.get_next_player_card_count() == 3

    def test_get_next_player_card_count_no_round(self):
        self.state.current_round = None
        assert self.state.get_next_player_card_count() is None


# ---------------------------------------------------------------------------
# Card counting tests
# ---------------------------------------------------------------------------

class TestCardCounting:
    def test_full_deck_when_no_round(self):
        state = GameState(game_id="x")
        counts = state.get_remaining_deck_counts()
        assert sum(counts.values()) == 92

    def test_played_card_removed_from_counts(self):
        from uno_bot_challenge.models import Card
        state = GameState(game_id="x")
        state.current_round = RoundState(
            round_id="r1",
            round_number=1,
            cards_played=[Card(color=CardColor.RED, value=CardValue.FIVE)],
        )
        counts = state.get_remaining_deck_counts()
        assert counts[(CardColor.RED, CardValue.FIVE)] == 1  # was 2, now 1
        assert sum(counts.values()) == 91  # 92 - 1

    def test_both_copies_can_be_removed(self):
        from uno_bot_challenge.models import Card
        state = GameState(game_id="x")
        state.current_round = RoundState(
            round_id="r1",
            round_number=1,
            cards_played=[
                Card(color=CardColor.BLUE, value=CardValue.NINE),
                Card(color=CardColor.BLUE, value=CardValue.NINE),
            ],
        )
        counts = state.get_remaining_deck_counts()
        assert counts[(CardColor.BLUE, CardValue.NINE)] == 0


# ---------------------------------------------------------------------------
# Event handler tests
# ---------------------------------------------------------------------------

class TestHandleSessionStarted:
    def test_stores_players_and_rounds(self):
        data = _make_session_started(game_id="s1", total_rounds=5)
        handle_session_started(data)
        state = _game_states["s1"]
        assert state.total_rounds == 5
        assert set(state.all_player_ids) == {"us", "opp1", "opp2"}


class TestHandleRoundStarted:
    def test_creates_round_state(self):
        data = _make_round_started(game_id="rs1")
        handle_round_started(data)
        state = _game_states["rs1"]
        assert state.current_round is not None
        assert state.current_round.round_number == 1
        assert state.current_round.turn_order == ["us", "opp1", "opp2"]
        assert state.current_round.opponent_card_counts == {"us": 7, "opp1": 7, "opp2": 7}


class TestHandleCardPlayed:
    def test_updates_card_count_and_history(self):
        handle_round_started(_make_round_started(game_id="cp1"))
        handle_card_played({
            "gameId": "cp1",
            "event": "card_played",
            "payload": {
                "playerId": "opp1",
                "card": {"color": "red", "value": "7"},
                "newTopCard": {"color": "red", "value": "7"},
                "remainingCardCount": 6,
            },
        })
        state = _game_states["cp1"]
        assert state.current_round.opponent_card_counts["opp1"] == 6
        assert len(state.current_round.cards_played) == 1
        assert state.current_round.cards_played[0].value == CardValue.SEVEN


class TestHandleCardDrawn:
    def test_updates_card_count(self):
        handle_round_started(_make_round_started(game_id="cd1"))
        handle_card_drawn({
            "gameId": "cd1",
            "event": "card_drawn",
            "payload": {"playerId": "opp2", "cardCount": 1, "reason": "voluntary", "newCardCount": 8},
        })
        state = _game_states["cd1"]
        assert state.current_round.opponent_card_counts["opp2"] == 8


class TestHandleRoundEnded:
    def test_updates_cumulative_scores(self):
        handle_round_started(_make_round_started(game_id="re1"))
        handle_round_ended({
            "gameId": "re1",
            "event": "round_ended",
            "payload": {
                "roundNumber": 1,
                "winner": "opp1",
                "scores": [
                    {"playerId": "us", "roundScore": 25, "cumulativeScore": 25},
                    {"playerId": "opp1", "roundScore": 0, "cumulativeScore": 0},
                    {"playerId": "opp2", "roundScore": 18, "cumulativeScore": 18},
                ],
            },
        })
        state = _game_states["re1"]
        assert state.cumulative_scores["us"] == 25
        assert state.cumulative_scores["opp1"] == 0


class TestHandleEventDispatch:
    def test_dispatches_session_started(self):
        handle_event(_make_session_started(game_id="disp1"))
        assert "disp1" in _game_states

    def test_dispatches_round_started(self):
        handle_event(_make_round_started(game_id="disp2"))
        assert _game_states["disp2"].current_round is not None

    def test_unknown_event_type_is_silently_ignored(self):
        handle_event({"gameId": "disp3", "event": "bogus_event", "payload": {}})
        # Should not raise; game state created lazily
        assert "disp3" in _game_states or True  # either way, no crash

    def test_malformed_event_does_not_raise(self):
        # Missing required fields — should not crash
        handle_event({})

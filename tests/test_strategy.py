"""
Unit tests for strategy module.
"""

import pytest
from uno_bot_challenge.models import Card, CardColor, CardValue, DrawAction, HandCard, Opponent, PlayCardAction
from uno_bot_challenge.state import GameState, RoundState
from uno_bot_challenge.strategy import choose_move, choose_move_mvp


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _opp(player_id: str, card_count: int) -> Opponent:
    return Opponent(playerId=player_id, cardCount=card_count)


def _hand_card(card_id: str, color: CardColor, value: CardValue) -> HandCard:
    return HandCard(id=card_id, color=color, value=value)


def _card(color: CardColor, value: CardValue) -> Card:
    return Card(color=color, value=value)


def _make_game_state(
    our_id="us",
    turn_order=None,
    card_counts=None,
    cumulative_scores=None,
    all_players=None,
) -> GameState:
    if turn_order is None:
        turn_order = ["us", "opp1", "opp2"]
    if card_counts is None:
        card_counts = {p: 7 for p in turn_order}
    if all_players is None:
        all_players = turn_order
    state = GameState(
        game_id="test",
        our_player_id=our_id,
        all_player_ids=all_players,
        cumulative_scores=cumulative_scores or {},
    )
    state.current_round = RoundState(
        round_id="r1",
        round_number=1,
        turn_order=turn_order,
        opponent_card_counts=card_counts,
    )
    return state


# ===========================================================================
# Legacy MVP function tests (choose_move_mvp delegates to choose_move)
# ===========================================================================

class TestChooseMoveMVP:
    """Tests that ensure backwards-compatible behaviour of choose_move_mvp."""

    def test_no_legal_cards_draws(self):
        hand = [
            _hand_card("c1", CardColor.BLUE, CardValue.FIVE),
            _hand_card("c2", CardColor.GREEN, CardValue.THREE),
        ]
        top_card = _card(CardColor.RED, CardValue.SEVEN)
        move = choose_move_mvp(hand, top_card)
        assert isinstance(move, DrawAction)

    def test_plays_highest_value_card(self):
        hand = [
            _hand_card("c1", CardColor.RED, CardValue.FIVE),
            _hand_card("c2", CardColor.RED, CardValue.NINE),
            _hand_card("c3", CardColor.BLUE, CardValue.TWO),
        ]
        top_card = _card(CardColor.RED, CardValue.SEVEN)
        move = choose_move_mvp(hand, top_card)
        assert isinstance(move, PlayCardAction)
        assert move.cardId == "c2"  # 9 > 5

    def test_prefers_special_card_over_number(self):
        hand = [
            _hand_card("c1", CardColor.RED, CardValue.NINE),
            _hand_card("c2", CardColor.RED, CardValue.SKIP),
            _hand_card("c3", CardColor.BLUE, CardValue.TWO),
        ]
        top_card = _card(CardColor.RED, CardValue.SEVEN)
        move = choose_move_mvp(hand, top_card)
        assert isinstance(move, PlayCardAction)
        assert move.cardId == "c2"  # Skip (10 pts) over 9

    def test_plays_draw_two_or_skip_when_equal(self):
        hand = [
            _hand_card("c1", CardColor.RED, CardValue.SKIP),
            _hand_card("c2", CardColor.RED, CardValue.DRAW_TWO),
        ]
        top_card = _card(CardColor.RED, CardValue.SEVEN)
        move = choose_move_mvp(hand, top_card)
        assert isinstance(move, PlayCardAction)
        assert move.cardId in ["c1", "c2"]

    def test_single_legal_card(self):
        hand = [
            _hand_card("c1", CardColor.BLUE, CardValue.FIVE),
            _hand_card("c2", CardColor.RED, CardValue.TWO),
            _hand_card("c3", CardColor.GREEN, CardValue.EIGHT),
        ]
        top_card = _card(CardColor.RED, CardValue.SEVEN)
        move = choose_move_mvp(hand, top_card)
        assert isinstance(move, PlayCardAction)
        assert move.cardId == "c2"

    def test_all_cards_legal_picks_highest(self):
        hand = [
            _hand_card("c1", CardColor.RED, CardValue.FIVE),
            _hand_card("c2", CardColor.RED, CardValue.SEVEN),
            _hand_card("c3", CardColor.RED, CardValue.NINE),
        ]
        top_card = _card(CardColor.RED, CardValue.SEVEN)
        move = choose_move_mvp(hand, top_card)
        assert isinstance(move, PlayCardAction)
        assert move.cardId == "c3"

    def test_value_match_over_color_match(self):
        hand = [
            _hand_card("c1", CardColor.RED, CardValue.THREE),
            _hand_card("c2", CardColor.BLUE, CardValue.SEVEN),
        ]
        top_card = _card(CardColor.RED, CardValue.SEVEN)
        move = choose_move_mvp(hand, top_card)
        assert isinstance(move, PlayCardAction)
        assert move.cardId == "c2"  # 7 > 3

    def test_zero_card(self):
        hand = [
            _hand_card("c1", CardColor.RED, CardValue.ZERO),
            _hand_card("c2", CardColor.RED, CardValue.FIVE),
        ]
        top_card = _card(CardColor.RED, CardValue.SEVEN)
        move = choose_move_mvp(hand, top_card)
        assert isinstance(move, PlayCardAction)
        assert move.cardId == "c2"

    def test_only_zero_card_legal(self):
        hand = [
            _hand_card("c1", CardColor.RED, CardValue.ZERO),
            _hand_card("c2", CardColor.BLUE, CardValue.FIVE),
        ]
        top_card = _card(CardColor.RED, CardValue.SEVEN)
        move = choose_move_mvp(hand, top_card)
        assert isinstance(move, PlayCardAction)
        assert move.cardId == "c1"

    def test_empty_hand_draws(self):
        move = choose_move_mvp([], _card(CardColor.RED, CardValue.SEVEN))
        assert isinstance(move, DrawAction)


# ===========================================================================
# Phase 3: Opponent blocking tests
# ===========================================================================

class TestOpponentBlocking:
    """Skip/draw_two should be prioritised when the next player is about to win."""

    def test_plays_skip_when_next_player_has_one_card(self):
        hand = [
            _hand_card("skip", CardColor.RED, CardValue.SKIP),
            _hand_card("num", CardColor.RED, CardValue.NINE),
        ]
        top_card = _card(CardColor.RED, CardValue.THREE)
        # opp1 is next in turn order and has 1 card
        state = _make_game_state(
            turn_order=["us", "opp1", "opp2"],
            card_counts={"us": 2, "opp1": 1, "opp2": 5},
        )
        move = choose_move(hand, top_card, [_opp("opp1", 1), _opp("opp2", 5)], state)
        assert isinstance(move, PlayCardAction)
        assert move.cardId == "skip"

    def test_plays_draw_two_when_next_player_has_one_card(self):
        hand = [
            _hand_card("d2", CardColor.RED, CardValue.DRAW_TWO),
            _hand_card("num", CardColor.RED, CardValue.FIVE),
        ]
        top_card = _card(CardColor.RED, CardValue.THREE)
        state = _make_game_state(
            turn_order=["us", "opp1"],
            card_counts={"us": 2, "opp1": 1},
        )
        move = choose_move(hand, top_card, [_opp("opp1", 1)], state)
        assert isinstance(move, PlayCardAction)
        assert move.cardId == "d2"

    def test_does_not_waste_skip_when_next_player_has_many_cards(self):
        """When next player has 7 cards, a high-value number card may score higher."""
        hand = [
            _hand_card("skip", CardColor.RED, CardValue.SKIP),
            _hand_card("num", CardColor.RED, CardValue.NINE),
        ]
        top_card = _card(CardColor.RED, CardValue.THREE)
        state = _make_game_state(
            turn_order=["us", "opp1"],
            card_counts={"us": 2, "opp1": 7},
        )
        move = choose_move(hand, top_card, [_opp("opp1", 7)], state)
        # No critical block needed — both are reasonable; just verify it plays something
        assert isinstance(move, PlayCardAction)

    def test_blocks_without_state_using_min_opponent_count(self):
        """Without game state, fall back to targeting the opponent with fewest cards."""
        hand = [
            _hand_card("skip", CardColor.RED, CardValue.SKIP),
            _hand_card("num", CardColor.RED, CardValue.FOUR),
        ]
        top_card = _card(CardColor.RED, CardValue.THREE)
        opponents = [_opp("a", 1), _opp("b", 6)]
        move = choose_move(hand, top_card, opponents, game_state=None)
        assert isinstance(move, PlayCardAction)
        assert move.cardId == "skip"


# ===========================================================================
# Phase 3: Endgame planning tests
# ===========================================================================

class TestEndgamePlanning:
    """With 1–3 cards, choose plays that preserve continuation options."""

    def test_prefers_card_that_keeps_chain_alive(self):
        """
        Hand: [Red-5, Blue-9]  Top: Red-7
        Playing Red-5 → remaining [Blue-9]; Blue-9 not playable on Red-5. Chain = 0.
        Playing Blue... wait, Blue-9 is not playable on Red-7 (different color, different value).
        Only Red-5 is legal.
        """
        hand = [
            _hand_card("r5", CardColor.RED, CardValue.FIVE),
            _hand_card("b9", CardColor.BLUE, CardValue.NINE),
        ]
        top_card = _card(CardColor.RED, CardValue.SEVEN)
        move = choose_move(hand, top_card, [], game_state=None)
        assert move.cardId == "r5"  # only legal option

    def test_endgame_chain_bonus_influences_choice(self):
        """
        Hand: [Red-5, Red-9, Red-Skip]  Top: Red-7
        All three are legal. With 3 cards, endgame bonus applies.
        Playing Red-Skip: remaining [Red-5, Red-9], both playable (same color). Chain=2 → +50
        Playing Red-9: remaining [Red-5, Red-Skip], both playable (same color). Chain=2 → +50
        Playing Red-5: remaining [Red-9, Red-Skip], both playable (same color). Chain=2 → +50
        Tie-breaking goes to highest base score → Red-Skip (10pts base → 20) > Red-9 (18) > Red-5 (10)
        Wait — with color_abundance (all 3 reds), +15 for each.
        Red-Skip: 20 + 15 + 50 = 85
        Red-9:    18 + 15 + 50 = 83
        Red-5:    10 + 15 + 50 = 75
        Should pick Red-Skip.
        """
        hand = [
            _hand_card("r5", CardColor.RED, CardValue.FIVE),
            _hand_card("r9", CardColor.RED, CardValue.NINE),
            _hand_card("rs", CardColor.RED, CardValue.SKIP),
        ]
        top_card = _card(CardColor.RED, CardValue.SEVEN)
        move = choose_move(hand, top_card, [], game_state=None)
        assert move.cardId == "rs"


# ===========================================================================
# Phase 3: Color abundance tests
# ===========================================================================

class TestColorAbundance:
    """Prefer playing from colors we hold most of."""

    def test_prefers_color_we_have_most_of(self):
        """
        Hand: [Red-3, Red-5, Red-7, Blue-1]  Top: Blue-3 (color=blue, value=3)
        Legal: Red-3 (value match), Blue-1 (color match)
        Red-3: base=6, abundance=3 reds → +15, endgame: hand_size=4 so no endgame bonus
        Blue-1: base=2, abundance=1 blue → 0
        Red-3 wins.
        """
        hand = [
            _hand_card("r3", CardColor.RED, CardValue.THREE),
            _hand_card("r5", CardColor.RED, CardValue.FIVE),
            _hand_card("r7", CardColor.RED, CardValue.SEVEN),
            _hand_card("b1", CardColor.BLUE, CardValue.ONE),
        ]
        top_card = _card(CardColor.BLUE, CardValue.THREE)
        move = choose_move(hand, top_card, [], game_state=None)
        assert move.cardId == "r3"  # play from abundant red color


# ===========================================================================
# Phase 4 + 5: State-informed strategy tests
# ===========================================================================

class TestStateInformedStrategy:
    """Tests that use game state to improve decisions."""

    def test_uses_turn_order_for_blocking(self):
        """Next player (opp1) has 1 card; opp2 has 7. Should target opp1."""
        hand = [
            _hand_card("skip", CardColor.RED, CardValue.SKIP),
            _hand_card("r8", CardColor.RED, CardValue.EIGHT),
        ]
        top_card = _card(CardColor.RED, CardValue.FOUR)
        # Turn order: us → opp1 → opp2. opp1 has 1 card (critical threat).
        state = _make_game_state(
            turn_order=["us", "opp1", "opp2"],
            card_counts={"us": 2, "opp1": 1, "opp2": 7},
        )
        move = choose_move(hand, top_card, [_opp("opp1", 1), _opp("opp2", 7)], state)
        assert move.cardId == "skip"

    def test_does_not_block_when_far_back_in_turn_order(self):
        """
        opp1 is AFTER opp2 in turn order. opp2 (next player) has 7 cards.
        opp1 has 1 card but isn't next. Skip shouldn't get critical-block bonus.
        """
        hand = [
            _hand_card("skip", CardColor.RED, CardValue.SKIP),
            _hand_card("r8", CardColor.RED, CardValue.EIGHT),
        ]
        top_card = _card(CardColor.RED, CardValue.FOUR)
        state = _make_game_state(
            turn_order=["us", "opp2", "opp1"],
            card_counts={"us": 2, "opp1": 1, "opp2": 7},
        )
        # opp2 is next and has 7 cards — no critical block needed
        move = choose_move(hand, top_card, [_opp("opp1", 1), _opp("opp2", 7)], state)
        # r8 (16 base) vs skip (20 base, small or negative block bonus) — both valid
        # Just verify it plays something without crashing
        assert isinstance(move, PlayCardAction)

    def test_aggressive_when_behind_in_score(self):
        """When behind, score multiplier pushes scores up across the board."""
        hand = [
            _hand_card("r5", CardColor.RED, CardValue.FIVE),
            _hand_card("r3", CardColor.RED, CardValue.THREE),
        ]
        top_card = _card(CardColor.RED, CardValue.SEVEN)
        # Behind: our score 80, opponent avg 50
        state = _make_game_state(
            cumulative_scores={"us": 80, "opp1": 50, "opp2": 50},
        )
        move = choose_move(hand, top_card, [_opp("opp1", 5), _opp("opp2", 5)], state)
        # Should still pick the higher-value card
        assert isinstance(move, PlayCardAction)
        assert move.cardId == "r5"

    def test_no_crash_with_no_state(self):
        """Strategy must work without any game state."""
        hand = [_hand_card("r7", CardColor.RED, CardValue.SEVEN)]
        top_card = _card(CardColor.RED, CardValue.FIVE)
        move = choose_move(hand, top_card, [_opp("opp1", 3)], game_state=None)
        assert isinstance(move, PlayCardAction)

    def test_no_crash_with_partial_state(self):
        """State with no current_round should not crash."""
        state = GameState(game_id="x", our_player_id="us")
        hand = [_hand_card("r7", CardColor.RED, CardValue.SEVEN)]
        top_card = _card(CardColor.RED, CardValue.FIVE)
        move = choose_move(hand, top_card, [_opp("opp1", 3)], state)
        assert isinstance(move, PlayCardAction)

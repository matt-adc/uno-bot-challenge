"""
Advanced bot features - optional game state tracker for more sophisticated strategies.

This module provides tools for tracking game history across multiple turns and rounds.
You can use this to improve bot strategy by analyzing:
- What cards other players have played (infer hand composition)
- Player tendencies (e.g., which players prefer certain colors)
- Card distribution in the deck
- Round progression and scoring patterns

This is OPTIONAL - the minimal viable bot works fine without it.
To use it:
  1. Create a GameTracker instance in main.py
  2. Pass game state to it via the /event endpoint
  3. Query it when making moves in /play

Example integration is shown at the bottom of this file.
"""

from typing import Dict, List, Set, Optional
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class CardStats:
    """Statistics about a card that was played."""
    card_id: str
    color: str
    value: str
    player_id: str
    timestamp: str
    round_number: int


@dataclass
class RoundStats:
    """Statistics for a completed round."""
    round_number: int
    winner: str
    scores: Dict[str, int] = field(default_factory=dict)
    cards_played: List[CardStats] = field(default_factory=list)
    skips_applied: int = 0
    draw_twos_applied: int = 0


class GameTracker:
    """
    Tracks game history across turns and rounds.
    
    Usage:
        tracker = GameTracker()
        
        # On each /event call:
        if event.event_type == "player_played_card":
            tracker.record_card_played(...)
        
        # When making decisions in /play:
        card_color_distribution = tracker.get_color_frequency(opponent_id)
    """
    
    def __init__(self):
        """Initialize the game tracker."""
        self.session_id: Optional[str] = None
        self.num_rounds: int = 0
        self.current_round: int = 0
        self.players: List[str] = []
        
        # Game history
        self.cards_played: List[CardStats] = []
        self.rounds_completed: List[RoundStats] = []
        
        # Per-player statistics
        self.player_color_plays: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self.player_value_plays: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self.player_draw_count: Dict[str, int] = defaultdict(int)
        self.player_cumulative_score: Dict[str, int] = defaultdict(int)
    
    def session_started(self, session_id: str, players: List[str], num_rounds: int):
        """Called when the session starts."""
        self.session_id = session_id
        self.players = players
        self.num_rounds = num_rounds
        self.current_round = 0
    
    def round_started(self, round_number: int):
        """Called when a new round starts."""
        self.current_round = round_number
    
    def record_card_played(self, player_id: str, card_id: str, color: str, value: str):
        """Record that a player played a card."""
        stats = CardStats(
            card_id=card_id,
            color=color,
            value=value,
            player_id=player_id,
            timestamp=datetime.now().isoformat(),
            round_number=self.current_round
        )
        self.cards_played.append(stats)
        
        # Update player statistics
        self.player_color_plays[player_id][color] += 1
        self.player_value_plays[player_id][value] += 1
    
    def record_card_drawn(self, player_id: str, count: int = 1):
        """Record that a player drew cards."""
        self.player_draw_count[player_id] += count
    
    def round_ended(self, round_number: int, winner: str, scores: Dict[str, int]):
        """Record round end and update cumulative scores."""
        round_stats = RoundStats(
            round_number=round_number,
            winner=winner,
            scores=scores
        )
        self.rounds_completed.append(round_stats)
        
        # Update cumulative scores
        for player_id, points in scores.items():
            self.player_cumulative_score[player_id] += points
    
    # ========================================================================
    # Query methods - use these to make smarter decisions
    # ========================================================================
    
    def get_color_frequency(self, player_id: str) -> Dict[str, float]:
        """
        Get the frequency of colors played by a player.
        
        Returns a dict like: {"red": 0.35, "blue": 0.25, "yellow": 0.20, "green": 0.20}
        Use this to infer what colors a player might have.
        """
        plays = self.player_color_plays.get(player_id, {})
        total = sum(plays.values())
        
        colors = ["red", "blue", "yellow", "green"]
        result = {}
        for color in colors:
            result[color] = plays.get(color, 0) / total if total > 0 else 0.25
        return result
    
    def get_value_frequency(self, player_id: str) -> Dict[str, float]:
        """
        Get the frequency of card values played by a player.
        
        Use this to infer what values (numbers, special cards) a player has.
        """
        plays = self.player_value_plays.get(player_id, {})
        total = sum(plays.values())
        
        result = {}
        for value, count in plays.items():
            result[value] = count / total if total > 0 else 0
        return result
    
    def get_opponent_stats(self, opponent_id: str) -> Dict[str, any]:
        """
        Get summary statistics for an opponent.
        
        Returns:
            {
                "cards_played": 15,
                "cards_drawn": 8,
                "total_draw_events": 2,
                "favorite_color": "red",
                "cumulative_score": 45
            }
        """
        color_freq = self.get_color_frequency(opponent_id)
        favorite_color = max(color_freq.items(), key=lambda x: x[1])[0] if color_freq else None
        
        cards_played = len([c for c in self.cards_played if c.player_id == opponent_id])
        cards_drawn = self.player_draw_count.get(opponent_id, 0)
        score = self.player_cumulative_score.get(opponent_id, 0)
        
        return {
            "cards_played": cards_played,
            "cards_drawn": cards_drawn,
            "favorite_color": favorite_color,
            "cumulative_score": score,
            "average_score_per_round": score / len(self.rounds_completed) if self.rounds_completed else 0
        }
    
    def get_leader(self) -> Optional[str]:
        """Get the player with the lowest cumulative score (winning position)."""
        if not self.player_cumulative_score:
            return None
        return min(self.player_cumulative_score.items(), key=lambda x: x[1])[0]
    
    def get_last_card_played(self) -> Optional[CardStats]:
        """Get the last card that was played."""
        return self.cards_played[-1] if self.cards_played else None
    
    def get_cards_played_this_round(self) -> List[CardStats]:
        """Get all cards played in the current round."""
        return [c for c in self.cards_played if c.round_number == self.current_round]


# ============================================================================
# Example: How to integrate the GameTracker into main.py
# ============================================================================

"""
# In main.py, replace the imports and global variables:

from game_logic import validate_and_select_move
from game_state_tracker import GameTracker  # Add this

# Create a global tracker
game_tracker = GameTracker()

# In the /event endpoint, add tracking:

@app.post("/event", response_model=EventResponse)
async def event(request: EventRequest) -> EventResponse:
    try:
        if request.event_type == "session_started":
            data = request.data
            game_tracker.session_started(
                session_id=request.session_id,
                players=data.get("players", []),
                num_rounds=data.get("num_rounds", 10)
            )
        
        elif request.event_type == "round_started":
            game_tracker.round_started(request.round_number)
        
        elif request.event_type == "player_played_card":
            data = request.data
            card = data.get("card", {})
            game_tracker.record_card_played(
                player_id=data.get("player_id"),
                card_id=card.get("id"),
                color=card.get("color"),
                value=card.get("value")
            )
        
        elif request.event_type == "player_drew_card":
            game_tracker.record_card_drawn(request.data.get("player_id"))
        
        elif request.event_type == "round_ended":
            data = request.data
            game_tracker.round_ended(
                round_number=request.round_number,
                winner=data.get("winner"),
                scores=data.get("scores", {})
            )
        
        return EventResponse(status="ok")
    except Exception as e:
        logger.error(f"Error in /event endpoint: {e}", exc_info=True)
        return EventResponse(status="ok")

# Then in /play, you can use the tracker:

@app.post("/play", response_model=PlayResponse)
async def play(request: PlayRequest) -> PlayResponse:
    try:
        # ... existing code ...
        
        # Use tracker for advanced strategy
        leader = game_tracker.get_leader()
        opponent_stats = game_tracker.get_opponent_stats(str(request.opponents[0].player_id))
        
        # This info can inform your move selection!
        action, card_id = validate_and_select_move(hand_dicts, discard_dict)
        
        return PlayResponse(action=action, card_id=card_id if action == "play_card" else None)
    except Exception as e:
        logger.error(f"Error in /play endpoint: {e}", exc_info=True)
        return PlayResponse(action="draw_card")
"""

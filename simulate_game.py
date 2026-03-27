#!/usr/bin/env python3
"""
Game simulator for UNO bot.
Simulates the game engine calling the bot's endpoints.
"""

import random
from typing import Any

import httpx

# Configuration
BOT_URL = "https://uno-bot-meowth.fly.dev"
GAME_ID = "sim_game_001"
ROUND_ID = "sim_round_001"
BOT_PLAYER_ID = "bot_meowth"
OPPONENT_IDS = ["bot_opponent_1", "bot_opponent_2", "bot_opponent_3"]

# Card definitions
COLORS = ["red", "blue", "green", "yellow"]
VALUES = ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "skip", "draw_two"]


class Card:
    """Represents a card."""

    def __init__(self, color: str, value: str, card_id: str | None = None):
        self.color = color
        self.value = value
        self.id = card_id or f"card_{random.randint(1000, 9999)}"

    def to_dict(self):
        """Convert to dict for API calls."""
        return {"id": self.id, "color": self.color, "value": self.value}

    def to_dict_no_id(self):
        """Convert to dict without ID (for top card)."""
        return {"color": self.color, "value": self.value}

    def matches(self, other: "Card") -> bool:
        """Check if this card matches another card."""
        return self.color == other.color or self.value == other.value

    def __repr__(self):
        return f"{self.color.upper()} {self.value.upper()}"


class GameSimulator:
    """Simulates an UNO game."""

    def __init__(self):
        self.bot_url = BOT_URL
        self.game_id = GAME_ID
        self.round_id = ROUND_ID
        self.bot_player_id = BOT_PLAYER_ID
        self.opponent_ids = OPPONENT_IDS
        self.turn = 0

        # Game state
        self.bot_hand: list[Card] = []
        self.top_card: Card | None = None
        self.opponent_cards = {opp_id: 7 for opp_id in OPPONENT_IDS}

        self.http_client = httpx.Client(timeout=30.0)

    def create_deck(self) -> list[Card]:
        """Create a shuffled deck."""
        deck = []
        for color in COLORS:
            for value in VALUES:
                # Add 2 of each card (simplified)
                deck.append(Card(color, value))
                deck.append(Card(color, value))
        random.shuffle(deck)
        return deck

    def deal_initial_hands(self):
        """Deal initial hands to all players."""
        deck = self.create_deck()

        # Deal 7 cards to bot
        self.bot_hand = deck[:7]
        deck = deck[7:]

        # Set initial top card (must be a number card)
        while True:
            self.top_card = deck.pop(0)
            if self.top_card.value.isdigit():
                break

        print("=" * 60)
        print(f"🎮 GAME SIMULATION - {self.game_id}")
        print("=" * 60)
        print(f"\n🤖 Bot: {self.bot_player_id}")
        print(f"👥 Opponents: {', '.join(self.opponent_ids)}")
        print(f"\n🃏 Initial top card: {self.top_card}")
        print(f"🎴 Bot hand ({len(self.bot_hand)} cards):")
        for card in self.bot_hand:
            print(f"   - {card}")
        print()

    def send_event(self, event_type: str, payload: dict[str, Any]):
        """Send an event to the bot."""
        event_data = {
            "gameId": self.game_id,
            "roundId": None if event_type.startswith("session") else self.round_id,
            "event": event_type,
            "payload": payload,
        }

        try:
            response = self.http_client.post(f"{self.bot_url}/event", json=event_data)
            response.raise_for_status()
            print(f"📤 Event sent: {event_type}")
        except Exception as e:
            print(f"⚠️  Error sending event: {e}")

    def play_turn(self) -> bool:
        """
        Play one turn for the bot.
        Returns True if bot wins, False otherwise.
        """
        self.turn += 1
        print(f"\n{'=' * 60}")
        print(f"🎯 TURN {self.turn}")
        print(f"{'=' * 60}")
        print(f"🃏 Top card: {self.top_card}")
        print(f"🎴 Bot hand ({len(self.bot_hand)} cards): {', '.join(str(c) for c in self.bot_hand)}")

        # Prepare /play request
        play_request = {
            "gameId": self.game_id,
            "roundId": self.round_id,
            "playerId": self.bot_player_id,
            "hand": [card.to_dict() for card in self.bot_hand],
            "topCard": self.top_card.to_dict_no_id(),
            "opponents": [
                {"playerId": opp_id, "cardCount": count}
                for opp_id, count in self.opponent_cards.items()
            ],
        }

        # Call /play endpoint
        try:
            print(f"\n📡 Calling /play endpoint...")
            response = self.http_client.post(f"{self.bot_url}/play", json=play_request)
            response.raise_for_status()
            move = response.json()

            if move["action"] == "play_card":
                card_id = move["cardId"]
                # Find and remove the played card
                played_card = None
                for i, card in enumerate(self.bot_hand):
                    if card.id == card_id:
                        played_card = self.bot_hand.pop(i)
                        break

                if played_card:
                    print(f"✅ Bot plays: {played_card}")
                    self.top_card = played_card

                    # Send card_played event
                    self.send_event(
                        "card_played",
                        {
                            "playerId": self.bot_player_id,
                            "card": played_card.to_dict_no_id(),
                            "newTopCard": played_card.to_dict_no_id(),
                            "remainingCardCount": len(self.bot_hand),
                        },
                    )

                    # Check if bot wins
                    if len(self.bot_hand) == 0:
                        print(f"\n🎉 BOT WINS! 🏆")
                        return True
                else:
                    print(f"⚠️  Invalid move: card {card_id} not in hand")
                    return False

            elif move["action"] == "draw":
                print(f"📥 Bot draws a card")
                # Add a random card to bot's hand
                new_card = Card(random.choice(COLORS), random.choice(VALUES))
                self.bot_hand.append(new_card)
                print(f"   Drew: {new_card}")

                # Send card_drawn event
                self.send_event(
                    "card_drawn",
                    {
                        "playerId": self.bot_player_id,
                        "cardCount": 1,
                        "reason": "voluntary",
                        "newCardCount": len(self.bot_hand),
                    },
                )

        except Exception as e:
            print(f"❌ Error during turn: {e}")
            return False

        # Simulate opponent turns (simplified - they just reduce card count)
        print(f"\n👥 Opponents' turns...")
        for opp_id in self.opponent_ids:
            if self.opponent_cards[opp_id] > 0:
                # 70% chance to play, 30% to draw
                if random.random() < 0.7 and self.opponent_cards[opp_id] > 1:
                    self.opponent_cards[opp_id] -= 1
                    # Change top card randomly
                    self.top_card = Card(random.choice(COLORS), random.choice(VALUES))
                    print(f"   {opp_id} plays (now {self.opponent_cards[opp_id]} cards)")
                else:
                    self.opponent_cards[opp_id] += 1
                    print(f"   {opp_id} draws (now {self.opponent_cards[opp_id]} cards)")

        return False

    def run_game(self, max_turns: int = 20):
        """Run a complete game simulation."""
        # Send session_started event
        self.send_event(
            "session_started",
            {
                "players": [
                    {"playerId": self.bot_player_id},
                    *[{"playerId": opp_id} for opp_id in self.opponent_ids],
                ],
                "totalRounds": 10,
            },
        )

        # Deal hands first so top_card is set
        self.deal_initial_hands()

        # Send round_started event
        self.send_event(
            "round_started",
            {
                "roundNumber": 1,
                "players": [
                    {"playerId": self.bot_player_id, "cardCount": len(self.bot_hand)},
                    *[
                        {"playerId": opp_id, "cardCount": count}
                        for opp_id, count in self.opponent_cards.items()
                    ],
                ],
                "topCard": self.top_card.to_dict_no_id(),
            },
        )

        # Play turns
        bot_won = False
        for _ in range(max_turns):
            bot_won = self.play_turn()
            if bot_won:
                break

            # Check if any opponent won (for demo, they don't)
            # In real game, opponents could win too

        # Game over
        print(f"\n{'=' * 60}")
        if bot_won:
            print(f"🏆 GAME OVER - BOT WINS!")
            print(f"🎴 Final hand: EMPTY (0 cards)")
        else:
            print(f"📊 GAME OVER - Max turns reached")
            print(f"🎴 Bot's final hand ({len(self.bot_hand)} cards): {', '.join(str(c) for c in self.bot_hand)}")
            # Calculate score
            score = 0
            for card in self.bot_hand:
                if card.value in ["skip", "draw_two"]:
                    score += 10
                else:
                    score += int(card.value)
            print(f"💯 Bot's score: {score} points")

        print(f"{'=' * 60}\n")

        # Send round_ended event
        self.send_event(
            "round_ended",
            {
                "roundNumber": 1,
                "winner": self.bot_player_id if bot_won else self.opponent_ids[0],
                "scores": [
                    {
                        "playerId": self.bot_player_id,
                        "roundScore": 0 if bot_won else score,
                        "cumulativeScore": 0 if bot_won else score,
                    },
                ],
            },
        )

        self.http_client.close()


if __name__ == "__main__":
    print("\n🎮 Starting UNO Game Simulation\n")
    print(f"🌐 Bot URL: {BOT_URL}\n")

    simulator = GameSimulator()
    simulator.run_game(max_turns=15)

    print("✅ Simulation complete!")

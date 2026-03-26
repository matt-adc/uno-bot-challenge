"""
Test script to validate the bot API locally.
Run this to send sample /play and /event requests to a running bot.

Usage:
  1. Start the bot: python main.py
  2. In another terminal: python test_bot.py
"""

import requests
import json
from typing import Dict, Any


BASE_URL = "http://localhost:8080"


def print_response(endpoint: str, response: requests.Response):
    """Pretty print API response."""
    print(f"\n{'='*60}")
    print(f"Endpoint: {endpoint}")
    print(f"Status: {response.status_code}")
    try:
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    except:
        print(f"Response: {response.text}")
    print(f"{'='*60}\n")


def test_health():
    """Test health check endpoint."""
    print("\n[TEST] Health Check")
    response = requests.get(f"{BASE_URL}/health")
    print_response("GET /health", response)
    assert response.status_code == 200


def test_play_with_playable_cards():
    """Test /play endpoint with cards that can be played."""
    print("\n[TEST] Play with Playable Cards")
    
    payload = {
        "session_id": "session-001",
        "round_number": 1,
        "player_id": "bot-001",
        "hand": [
            {"id": "card-1", "color": "red", "value": "5"},
            {"id": "card-2", "color": "blue", "value": "7"},
            {"id": "card-3", "color": "red", "value": "skip"},
            {"id": "card-4", "color": "yellow", "value": "9"},
        ],
        "discard_top": {
            "id": "card-0",
            "color": "red",
            "value": "3"
        },
        "opponents": [
            {"player_id": "bot-002", "card_count": 5},
            {"player_id": "bot-003", "card_count": 8},
            {"player_id": "bot-004", "card_count": 3},
        ]
    }
    
    response = requests.post(f"{BASE_URL}/play", json=payload)
    print_response("POST /play", response)
    
    result = response.json()
    assert response.status_code == 200
    assert result["action"] in ["play_card", "draw_card"]
    if result["action"] == "play_card":
        assert result["card_id"] is not None


def test_play_with_no_playable_cards():
    """Test /play endpoint with no playable cards (should draw)."""
    print("\n[TEST] Play with No Playable Cards")
    
    payload = {
        "session_id": "session-001",
        "round_number": 2,
        "player_id": "bot-001",
        "hand": [
            {"id": "card-1", "color": "blue", "value": "5"},
            {"id": "card-2", "color": "blue", "value": "7"},
            {"id": "card-3", "color": "green", "value": "draw_two"},
        ],
        "discard_top": {
            "id": "card-0",
            "color": "red",
            "value": "3"
        },
        "opponents": [
            {"player_id": "bot-002", "card_count": 5},
        ]
    }
    
    response = requests.post(f"{BASE_URL}/play", json=payload)
    print_response("POST /play", response)
    
    result = response.json()
    assert response.status_code == 200
    # Should draw since no cards match red/3
    assert result["action"] == "draw_card"


def test_play_with_special_cards():
    """Test /play endpoint prefers special cards."""
    print("\n[TEST] Play with Special Cards (Skip/Draw Two)")
    
    payload = {
        "session_id": "session-001",
        "round_number": 3,
        "player_id": "bot-001",
        "hand": [
            {"id": "card-1", "color": "red", "value": "2"},
            {"id": "card-2", "color": "red", "value": "skip"},
            {"id": "card-3", "color": "blue", "value": "7"},
        ],
        "discard_top": {
            "id": "card-0",
            "color": "red",
            "value": "8"
        },
        "opponents": [
            {"player_id": "bot-002", "card_count": 4},
        ]
    }
    
    response = requests.post(f"{BASE_URL}/play", json=payload)
    print_response("POST /play", response)
    
    result = response.json()
    assert response.status_code == 200
    # Should prefer the skip card (special)
    if result["action"] == "play_card":
        assert result["card_id"] == "card-2"


def test_event_session_started():
    """Test /event endpoint with session_started event."""
    print("\n[TEST] Event - Session Started")
    
    payload = {
        "session_id": "session-001",
        "event_type": "session_started",
        "round_number": 0,
        "data": {
            "num_rounds": 10,
            "players": ["bot-001", "bot-002", "bot-003", "bot-004"]
        }
    }
    
    response = requests.post(f"{BASE_URL}/event", json=payload)
    print_response("POST /event", response)
    assert response.status_code == 200


def test_event_round_started():
    """Test /event endpoint with round_started event."""
    print("\n[TEST] Event - Round Started")
    
    payload = {
        "session_id": "session-001",
        "event_type": "round_started",
        "round_number": 1,
        "data": {
            "dealer": "bot-001"
        }
    }
    
    response = requests.post(f"{BASE_URL}/event", json=payload)
    print_response("POST /event", response)
    assert response.status_code == 200


def test_event_player_played_card():
    """Test /event endpoint with player_played_card event."""
    print("\n[TEST] Event - Player Played Card")
    
    payload = {
        "session_id": "session-001",
        "event_type": "player_played_card",
        "round_number": 1,
        "data": {
            "player_id": "bot-002",
            "card": {"id": "card-10", "color": "blue", "value": "5"}
        }
    }
    
    response = requests.post(f"{BASE_URL}/event", json=payload)
    print_response("POST /event", response)
    assert response.status_code == 200


def test_event_round_ended():
    """Test /event endpoint with round_ended event."""
    print("\n[TEST] Event - Round Ended")
    
    payload = {
        "session_id": "session-001",
        "event_type": "round_ended",
        "round_number": 1,
        "data": {
            "winner": "bot-003",
            "scores": {
                "bot-001": 15,
                "bot-002": 23,
                "bot-003": 0,
                "bot-004": 18
            }
        }
    }
    
    response = requests.post(f"{BASE_URL}/event", json=payload)
    print_response("POST /event", response)
    assert response.status_code == 200


def run_all_tests():
    """Run all test cases."""
    tests = [
        ("Health Check", test_health),
        ("Play with Playable Cards", test_play_with_playable_cards),
        ("Play with No Playable Cards", test_play_with_no_playable_cards),
        ("Play with Special Cards", test_play_with_special_cards),
        ("Event - Session Started", test_event_session_started),
        ("Event - Round Started", test_event_round_started),
        ("Event - Player Played Card", test_event_player_played_card),
        ("Event - Round Ended", test_event_round_ended),
    ]
    
    print("\n" + "="*60)
    print("UNO BOT TEST SUITE")
    print("="*60)
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        try:
            test_func()
            print(f"✓ {test_name}")
            passed += 1
        except AssertionError as e:
            print(f"✗ {test_name}: {e}")
            failed += 1
        except Exception as e:
            print(f"✗ {test_name}: {e}")
            failed += 1
    
    print("\n" + "="*60)
    print(f"Results: {passed} passed, {failed} failed")
    print("="*60 + "\n")
    
    return failed == 0


if __name__ == "__main__":
    import sys
    
    try:
        success = run_all_tests()
        sys.exit(0 if success else 1)
    except requests.exceptions.ConnectionError:
        print(
            "\n ERROR: Could not connect to bot at " + BASE_URL + "\n"
            "Make sure the bot is running: python main.py\n"
        )
        sys.exit(1)

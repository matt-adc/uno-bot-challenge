"""
UNO Bot - Main application with /play and /event endpoints.
Built with FastAPI for async HTTP handling.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import logging

from game_logic import validate_and_select_move

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="UNO Bot")


# ============================================================================
# Request/Response Models
# ============================================================================

class Card(BaseModel):
    """Represents a card in game requests."""
    id: str
    color: str
    value: str


class OpponentInfo(BaseModel):
    """Information about an opponent."""
    player_id: str
    card_count: int


class PlayRequest(BaseModel):
    """Request body for the /play endpoint."""
    session_id: str
    round_number: int
    player_id: str
    hand: List[Card]
    discard_top: Card
    opponents: List[OpponentInfo]


class PlayResponse(BaseModel):
    """Response for the /play endpoint."""
    action: str  # "play_card" or "draw_card"
    card_id: Optional[str] = None  # Required if action == "play_card"


class EventRequest(BaseModel):
    """Request body for the /event endpoint."""
    session_id: str
    event_type: str
    round_number: int
    data: Dict[str, Any]


class EventResponse(BaseModel):
    """Response for the /event endpoint."""
    status: str = "ok"


# ============================================================================
# Endpoints
# ============================================================================

@app.post("/play", response_model=PlayResponse)
async def play(request: PlayRequest) -> PlayResponse:
    """
    Handle a play request.
    
    The engine calls this endpoint when it's the bot's turn.
    The bot must return either:
    - action: "play_card" with a card_id from the hand
    - action: "draw_card"
    """
    try:
        logger.info(
            f"Play request: session={request.session_id}, "
            f"round={request.round_number}, hand_size={len(request.hand)}, "
            f"discard={request.discard_top.value}/{request.discard_top.color}"
        )
        
        # Convert Pydantic models to dicts for game logic
        hand_dicts = [{"id": c.id, "color": c.color, "value": c.value} for c in request.hand]
        discard_dict = {
            "id": request.discard_top.id,
            "color": request.discard_top.color,
            "value": request.discard_top.value
        }
        
        # Get the move from game logic
        action, card_id = validate_and_select_move(hand_dicts, discard_dict)
        
        logger.info(f"Selected action: {action} (card: {card_id})")
        
        return PlayResponse(
            action=action,
            card_id=card_id if action == "play_card" else None
        )
    
    except Exception as e:
        logger.error(f"Error in /play endpoint: {e}", exc_info=True)
        # Return a safe default: draw a card
        return PlayResponse(action="draw_card")


@app.post("/event", response_model=EventResponse)
async def event(request: EventRequest) -> EventResponse:
    """
    Handle a game event notification.
    
    The engine calls this endpoint to notify about game events such as:
    - session_started
    - round_started
    - player_played_card
    - player_drew_card
    - draw_two_applied
    - skip_applied
    - round_ended
    - session_ended
    
    This is optional to use for strategy, but must be implemented.
    Currently a no-op; can be extended to track game history.
    """
    try:
        logger.info(
            f"Event: type={request.event_type}, "
            f"session={request.session_id}, round={request.round_number}"
        )
        
        # In a minimal viable bot, we simply acknowledge the event
        # In an advanced bot, we would update internal state here
        
        return EventResponse(status="ok")
    
    except Exception as e:
        logger.error(f"Error in /event endpoint: {e}", exc_info=True)
        return EventResponse(status="ok")


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.get("/")
async def root():
    """Root endpoint with basic info."""
    return {
        "name": "UNO Bot",
        "version": "1.0.0",
        "endpoints": {
            "play": "POST /play",
            "event": "POST /event",
            "health": "GET /health"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)

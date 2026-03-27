"""
FastAPI application for UNO bot.

Exposes two HTTP endpoints:
- POST /play: Make a move when it's the bot's turn
- POST /event: Receive game event notifications (used for state tracking)
"""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from uno_bot_challenge.models import DrawAction, PlayRequest, PlayResponse
from uno_bot_challenge.state import get_or_create_game_state, handle_event
from uno_bot_challenge.strategy import choose_move

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="UNO Bot Challenge",
    description="UNO bot implementation for competitive play",
    version="0.2.0",
)


@app.get("/")
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok", "message": "UNO bot is running"}


@app.post("/play")
async def play(request: PlayRequest) -> PlayResponse:
    """
    Make a move when it's the bot's turn.

    Uses game state tracked from /event notifications to make an informed decision.
    Falls back to a safe draw on any error to avoid invalid-move penalties.
    """
    try:
        logger.info(
            f"Received /play request - Game: {request.gameId}, "
            f"Round: {request.roundId}, Hand size: {len(request.hand)}, "
            f"Opponents: {[(o.playerId, o.cardCount) for o in request.opponents]}"
        )

        # Sync latest card counts from this request into game state
        game_state = get_or_create_game_state(request.gameId)
        game_state.update_from_play_request(request.playerId, request.opponents)

        move = choose_move(request.hand, request.topCard, request.opponents, game_state)

        if hasattr(move, "cardId"):
            logger.info(f"Playing card: {move.cardId}")
        else:
            logger.info("Drawing a card")

        return move

    except Exception as e:
        logger.error(f"Error in /play endpoint: {e}", exc_info=True)
        return DrawAction(action="draw")


@app.post("/event")
async def event(request: Request) -> dict[str, Any]:
    """
    Receive and process game event notifications.

    Updates in-memory game state so /play decisions can be informed by:
    - Turn order (round_started)
    - Live opponent card counts (card_played, card_drawn)
    - Cumulative scores (round_ended)
    - Card history for counting (card_played)
    """
    try:
        event_data = await request.json()
        event_type = event_data.get("event", "unknown")
        game_id = event_data.get("gameId", "unknown")
        round_id = event_data.get("roundId", "unknown")

        logger.info(f"Received event: {event_type} - Game: {game_id}, Round: {round_id}")

        handle_event(event_data)

        return {}

    except Exception as e:
        logger.error(f"Error in /event endpoint: {e}", exc_info=True)
        return {}


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Global exception handler — always returns HTTP 200 to avoid invalid-move penalties.
    """
    logger.error(f"Unhandled exception: {exc}", exc_info=True)

    if request.url.path == "/play":
        return JSONResponse(status_code=200, content={"action": "draw"})

    return JSONResponse(status_code=200, content={})


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "uno_bot_challenge.main:app",
        host="0.0.0.0",
        port=8000,
        log_level="info",
    )

"""
FastAPI application for UNO bot.

Exposes two HTTP endpoints:
- POST /play: Make a move when it's the bot's turn
- POST /event: Receive game event notifications
"""

import logging
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from uno_bot_challenge.models import AnyEvent, PlayRequest, PlayResponse
from uno_bot_challenge.strategy import choose_move_mvp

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
    version="0.1.0",
)


@app.get("/")
async def health_check() -> dict[str, str]:
    """
    Health check endpoint.

    Returns:
        Status message indicating the bot is running
    """
    return {"status": "ok", "message": "UNO bot is running"}


@app.post("/play")
async def play(request: PlayRequest) -> PlayResponse:
    """
    Make a move when it's the bot's turn.

    This endpoint is called by the game engine when it's our bot's turn.
    We must respond with either a play_card or draw action.

    Args:
        request: PlayRequest containing game state (hand, top card, opponents)

    Returns:
        PlayResponse: Either PlayCardAction or DrawAction

    Raises:
        HTTPException: If an error occurs (will result in invalid move penalty)
    """
    try:
        logger.info(
            f"Received /play request - Game: {request.gameId}, "
            f"Round: {request.roundId}, Hand size: {len(request.hand)}"
        )

        # Use MVP strategy to choose move
        move = choose_move_mvp(request.hand, request.topCard)

        logger.info(f"Chosen move: {move.action}")
        if hasattr(move, "cardId"):
            logger.info(f"Playing card: {move.cardId}")

        return move

    except Exception as e:
        # Log error but try to return a safe response
        logger.error(f"Error in /play endpoint: {e}", exc_info=True)

        # If we have any error, try to draw (always safe)
        # This prevents invalid move penalties
        from uno_bot_challenge.models import DrawAction

        return DrawAction(action="draw")


@app.post("/event")
async def event(request: Request) -> dict[str, Any]:
    """
    Receive game event notifications.

    This endpoint is called by the game engine to notify us about:
    - Session start/end
    - Round start/end
    - Cards played/drawn
    - Player skipped
    - Penalties applied

    For MVP, this is a no-op implementation that just acknowledges receipt.

    Args:
        request: Raw request (we'll parse as needed)

    Returns:
        Empty dict (engine ignores response body)
    """
    try:
        # Parse the event data
        event_data = await request.json()

        # Log the event for debugging
        event_type = event_data.get("event", "unknown")
        game_id = event_data.get("gameId", "unknown")
        round_id = event_data.get("roundId", "unknown")

        logger.info(
            f"Received event: {event_type} - Game: {game_id}, Round: {round_id}"
        )

        # MVP: No-op implementation
        # Future: Track game state, opponent behavior, etc.

        return {}

    except Exception as e:
        # Log error but still return 200
        # Events are informational - failures shouldn't crash the bot
        logger.error(f"Error in /event endpoint: {e}", exc_info=True)
        return {}


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Global exception handler to ensure we always return 200.

    This prevents unexpected errors from causing invalid move penalties.

    Args:
        request: The request that caused the exception
        exc: The exception that was raised

    Returns:
        JSONResponse with error details (but still 200 status)
    """
    logger.error(f"Unhandled exception: {exc}", exc_info=True)

    # For /play endpoint, return a safe draw action
    if request.url.path == "/play":
        from uno_bot_challenge.models import DrawAction

        return JSONResponse(
            status_code=200,
            content={"action": "draw"},
        )

    # For other endpoints, return empty object
    return JSONResponse(
        status_code=200,
        content={},
    )


if __name__ == "__main__":
    import uvicorn

    # Run the server
    uvicorn.run(
        "uno_bot_challenge.main:app",
        host="0.0.0.0",
        port=8000,
        log_level="info",
    )

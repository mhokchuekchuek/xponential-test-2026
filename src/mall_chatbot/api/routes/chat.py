"""Chat routes for the mall chatbot API."""

from fastapi import APIRouter, Depends, HTTPException

from src.mall_chatbot.api.schemas.chat import ChatRequest, ChatResponse, ShopSource
from src.mall_chatbot.dependencies.mall_chatbot import get_chatbot_service
from src.mall_chatbot.usecases.chatbot.main import ChatbotService

router = APIRouter()


@router.post("/chat", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    service: ChatbotService = Depends(get_chatbot_service),
) -> ChatResponse:
    """Generate a grounded mall chatbot response."""
    try:
        result = service.chat(
            query=request.query,
            thread_id=request.thread_id,
            user_id=request.user_id,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Mall chatbot service is unavailable.",
        ) from exc

    sources = None
    if request.include_sources:
        sources = [ShopSource(**source) for source in result.get("sources", [])]

    return ChatResponse(
        response=result.get("response", ""),
        thread_id=result.get("thread_id"),
        sources=sources,
        steps=result.get("steps") if request.include_steps else None,
    )

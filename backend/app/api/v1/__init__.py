from fastapi import APIRouter

from app.api.v1 import analytics, api_keys, auth, chat, feedback, health, knowledge

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(knowledge.router)
api_router.include_router(chat.router)
api_router.include_router(feedback.router)
api_router.include_router(api_keys.router)
api_router.include_router(analytics.router)

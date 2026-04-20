from fastapi import APIRouter
from backend.database import get_leaderboard

router = APIRouter()

@router.get("/leaderboard")
def leaderboard():
    return get_leaderboard()
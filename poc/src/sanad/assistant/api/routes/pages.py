from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

VIEWS = Path(__file__).parents[1] / "views"
router = APIRouter(include_in_schema=False)


@router.get("/desk")
def policy_desk() -> FileResponse:
    return FileResponse(VIEWS / "desk.html")


@router.get("/desk.js")
def policy_desk_script() -> FileResponse:
    return FileResponse(VIEWS / "desk.js")


@router.get("/")
def chat_page() -> FileResponse:
    return FileResponse(VIEWS / "chat.html")

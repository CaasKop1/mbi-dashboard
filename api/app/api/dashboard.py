from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.engine import Connection

from app.db import get_connection
from app.services.dashboard import build_dashboard


router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/dashboard")
def dashboard(
    year: int = Query(default=2026, ge=2000, le=2100),
    connection: Connection = Depends(get_connection),
):
    try:
        return build_dashboard(connection, year)
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

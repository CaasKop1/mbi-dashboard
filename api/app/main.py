from fastapi import FastAPI
from sqlalchemy import text

from app.api.dashboard import router as dashboard_router
from app.db import engine


app = FastAPI(
    title="PlayRena Business Intelligence API",
    description="Dashboard data and Plotly chart specifications for PlayRena.",
    version="1.0.0",
)
app.include_router(dashboard_router)


@app.get("/")
def root():
    return {"message": "PlayRena Business Intelligence API"}


@app.get("/health")
def health_check():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"status": "healthy"}

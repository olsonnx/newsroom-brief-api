import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Query

from app.db import get_stats, init_db, list_briefs, save_brief
from app.llm import analyze_press_release
from app.schemas import AnalyzeRequest, AnalyzeResponse

load_dotenv()
API_KEY = os.getenv("API_KEY")

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield
    
app = FastAPI(
    title="Newsroom Brief API",
    description="AI-powered press release analyzer with SQLite storage and anti-hallucination evals.",
    lifespan=lifespan,
)

def verify_api_key(x_api_key: str = Header(...)) -> None:
    if not API_KEY or x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API key")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/analyze", response_model=AnalyzeResponse, dependencies=[Depends(verify_api_key)])
def analyze(payload: AnalyzeRequest):
    try:
        analysis, latency_ms = analyze_press_release(payload.source_name,payload.raw_text)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"LLM error: {e}")

    brief_id = save_brief(payload.source_name, payload.raw_text, analysis, latency_ms)
    return AnalyzeResponse(id=brief_id, source_name=payload.source_name, analysis=analysis, latency_ms=latency_ms)

@app.get("/briefs", dependencies=[Depends(verify_api_key)])
def get_briefs(
    limit: int = Query(default=20, ge=1, le=100),
    min_priority: int = Query(default=1, ge=1, le=5),
):
    return list_briefs(limit=limit, min_priority=min_priority)


@app.get("/stats", dependencies=[Depends(verify_api_key)])
def stats():
    return get_stats()
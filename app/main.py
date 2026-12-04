from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

# Umgebungsvariablen aus .env laden (muss vor Pipeline-Import erfolgen)
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

from app.knowledge_base import AVB_KNOWLEDGE_BASE, SCENARIOS  # noqa: E402
from app.pipeline import MODEL_NAME, run_claim_pipeline  # noqa: E402
from app.schemas import AnalyzeRequest, AnalyzeResponse  # noqa: E402

app = FastAPI(
    title="Claim-AI Architecture & Business-Case Workbench",
    description="Konzept-Prototyp zur KI-Transformation im Schadenmanagement",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = BASE_DIR / "static"
STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
async def serve_frontend() -> FileResponse:
    index_path = STATIC_DIR / "index.html"
    return FileResponse(str(index_path))


@app.get("/api/health")
async def health_check() -> dict:
    return {"status": "ok", "model": MODEL_NAME}


@app.get("/api/scenarios")
async def get_scenarios() -> dict:
    return {
        "scenarios": SCENARIOS,
        "avb_knowledge_base": AVB_KNOWLEDGE_BASE.strip(),
    }


@app.post("/api/analyze-claim", response_model=AnalyzeResponse)
async def analyze_claim(request: AnalyzeRequest) -> AnalyzeResponse:
    return run_claim_pipeline(request)
    
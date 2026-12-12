from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.pipeline import run_analysis_pipeline
from app.schemas import AnalyzeRequest, AnalyzeResponse

# Create the FastAPI application instance
app = FastAPI(title="BriefReady Backend")

# Allow requests from configured frontend origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
    """Return a clean 500 JSON message without leaking internal tracebacks or user text."""
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred while processing the request."},
    )


@app.get("/health")
def health_check() -> dict[str, str]:
    """Return a simple health status response."""
    return {"status": "ok"}


@app.post("/analyze", response_model=AnalyzeResponse)
def analyze_request(payload: AnalyzeRequest) -> AnalyzeResponse:
    """Validate client request text and return structured brief analysis (stateless)."""
    raw_text = payload.text

    # Step 0: Reject empty/whitespace-only input without logging user text
    if not raw_text or not raw_text.strip():
        raise HTTPException(
            status_code=422,
            detail="Request text must not be empty.",
        )

    # Step 0: Enforce configurable maximum character length
    if len(raw_text) > settings.max_input_chars:
        raise HTTPException(
            status_code=422,
            detail=f"Request text exceeds maximum length of {settings.max_input_chars} characters.",
        )

    return run_analysis_pipeline(raw_text)
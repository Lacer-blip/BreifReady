from fastapi import FastAPI

# Create the FastAPI application instance
app = FastAPI(title="BriefReady Backend")


@app.get("/health")
def health_check() -> dict[str, str]:
    """Return a simple health status response."""
    return {"status": "ok"}
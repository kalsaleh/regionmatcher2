"""
Region Classifier API Server

A FastAPI-based backend for classifying companies into geographic regions
(EMEA, AMER, APAC) using AI-powered analysis and domain-based detection.
"""
import logging
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from config import settings
from routes import router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Create the main app
app = FastAPI(
    title="Region Classifier API",
    description="AI-powered company region classification and data enrichment",
    version="2.0.0"
)

# Include API router
app.include_router(router)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint for container orchestration."""
    return {"status": "healthy", "version": "2.0.0"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG
    )

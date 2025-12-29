"""
FastAPI backend for Content Moderation & Community Safety Platform.

Provides REST API endpoints for:
- Content submission and moderation
- User management
- Appeal processing
- Statistics and reporting
"""

import os
# Disable ChromaDB telemetry to avoid warnings
os.environ["ANONYMIZED_TELEMETRY"] = "False"

import sys
import logging
from pathlib import Path
from contextlib import asynccontextmanager

# Configure UTF-8 encoding for Windows console
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

# Add src to path
sys.path.append(str(Path(__file__).parent))

from database.moderation_db import ModerationDatabase
from database.auth_db import AuthDatabase
from agents.workflow import create_moderation_workflow
from ml.ml_classifier import preload_ml_models, MLConfig

# Import dependencies module to set global instances
import dependencies

# Import routers
from routes import (
    auth_routes,
    content_routes,
    appeal_routes,
    hitl_routes,
    system_routes
)

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(message)s')
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown."""
    
    # Startup
    logger.info("\n" + "=" * 40)
    logger.info("Starting Content Moderation API")
    logger.info("=" * 40)

    # Initialize database connections
    logger.info("\nInitializing databases...")
    try:
        dependencies.db = ModerationDatabase("databases/moderation_data.db")
        logger.info("✓ Moderation database initialized")
    except Exception as e:
        logger.error(f"✗ Failed to initialize moderation database: {e}")
        raise

    try:
        dependencies.auth_db = AuthDatabase("databases/moderation_auth.db")
        logger.info("✓ Auth database initialized")
    except Exception as e:
        logger.error(f"✗ Failed to initialize auth database: {e}")
        raise

    # Initialize workflow
    logger.info("Creating moderation workflow...")
    fast_mode_enabled = os.getenv("ENABLE_FAST_MODE", "true").lower() == "true"
    logger.info(f"   Fast Mode: {'✅ Enabled' if fast_mode_enabled else '❌ Disabled'}")
    if fast_mode_enabled:
        max_length = os.getenv("FAST_MODE_MAX_LENGTH", "200")
        content_types = os.getenv("FAST_MODE_CONTENT_TYPES", "story_comment")
        logger.info(f"   Fast Mode Max Length: {max_length} chars")
        logger.info(f"   Fast Mode Content Types: {content_types}")
    
    dependencies.workflow = create_moderation_workflow(dependencies.db, enable_fast_mode=fast_mode_enabled)

    # Preload ML models if enabled
    logger.info("\n" + "=" * 40)
    logger.info("\nML Configuration:")
    logger.info(f"   USE_ML_MODELS: {MLConfig.is_ml_enabled()}")
    logger.info(f"   ML_PRIMARY_MODEL: {MLConfig.get_primary_model()}")
    logger.info(f"   ML_USE_ENSEMBLE: {MLConfig.use_ensemble()}")
    logger.info(f"   ML_PRELOAD_MODELS: {MLConfig.should_preload()}")
    logger.info(f"   ML_DEVICE: {MLConfig.get_device()}")
    
    if MLConfig.is_ml_enabled() and MLConfig.should_preload():
        logger.info("\nPreloading ML models (this may take a moment)...")
        ml_status = preload_ml_models()
        dependencies.ml_status = ml_status
        if ml_status.get("status") == "success":
            logger.info(f"ML models loaded on {ml_status.get('device')}")
            logger.info(f"   Models: {', '.join(ml_status.get('models_available', []))}")
        elif ml_status.get("status") == "skipped":
            logger.info("ML preload skipped")
        else:
            logger.info(f"ML preload: {ml_status.get('status')} - {ml_status.get('error', 'unknown')}")
    else:
        logger.info("\nUsing keyword-based detection (ML models disabled)")
        dependencies.ml_status = {"status": "disabled", "ml_enabled": False}

    logger.info("\n" + "=" * 40)
    logger.info("API ready to accept requests")
    logger.info("=" * 40 + "\n")

    yield

    # Shutdown
    logger.info("\nShutting down Content Moderation API")


app = FastAPI(
    title="Content Moderation & Community Safety API",
    description="Multi-agent AI system for automated content moderation",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(system_routes.router)
app.include_router(auth_routes.router)
app.include_router(content_routes.router)
app.include_router(appeal_routes.router)
app.include_router(hitl_routes.router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
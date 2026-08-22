from contextlib import asynccontextmanager
from fastapi import FastAPI
from api.routes import health
from utils.logger import logger

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    logger.info("SkillStar FastAPI Backend is starting...")
    yield
    # Shutdown actions
    logger.info("SkillStar FastAPI Backend is shutting down...")

app = FastAPI(
    title="SkillStar API", 
    description="Backend API for SkillStar platform",
    version="0.1.0", 
    lifespan=lifespan
)

# Register routes
app.include_router(health.router)

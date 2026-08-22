from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from config.database import get_db

router = APIRouter()

@router.get("/health")
async def health_check(db: AsyncSession = Depends(get_db)):
    """Check health of the backend API application and its database connection."""
    db_status = "connected"
    try:
        # Execute simple ping query on the database connection
        await db.execute(text("SELECT 1"))
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"
        
    return {
        "status": "ok" if db_status == "connected" else "degraded",
        "database": db_status,
        "service": "SkillStar API is running"
    }

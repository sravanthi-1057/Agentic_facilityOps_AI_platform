
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database.mysql import init_sql_database
from app.database.mongodb import init_mongo_database

from app.routes.health import router as health_router
from app.routes.facilities import router as facilities_router
from app.routes.energy import router as energy_router
from app.routes.agent import router as agent_router
from app.routes.maintenance import router as maintenance_router
from app.routes.occupancy import router as occupancy_router
from app.routes.security import router as security_router
from app.routes.cost_optimization import router as cost_optimization_router
from app.routes.orchestration import router as orchestration_router
from app.routes.intelligence import router as intelligence_router
from app.routes.reports import router as reports_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)

logger = logging.getLogger("facilityops")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing Agentic FacilityOps AI Platform Backend...")

    try:
        init_sql_database()
        logger.info("SQL database initialization completed.")
    except Exception as e:
        logger.exception("SQL database initialization failed: %s", e)

    try:
        init_mongo_database()
        logger.info("MongoDB initialization completed.")
    except Exception as e:
        logger.exception("MongoDB initialization failed: %s", e)

    logger.info(
        "Backend startup completed. Automatic database seeding skipped."
    )

    yield

    logger.info("Shutting down Agentic FacilityOps AI Platform...")


app = FastAPI(
    title=settings.PROJECT_NAME,
    description=(
        "Agentic AI-powered Facility Operations Platform for Energy "
        "Intelligence, Monitoring, Anomaly Detection, and Optimization."
    ),
    version=settings.VERSION,
    lifespan=lifespan
)


# CORS Middleware
_origins = [
    origin.strip()
    for origin in (settings.CORS_ORIGINS or "*").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register API Routers
app.include_router(health_router, prefix=settings.API_PREFIX)
app.include_router(facilities_router, prefix=settings.API_PREFIX)
app.include_router(energy_router, prefix=settings.API_PREFIX)
app.include_router(agent_router, prefix=settings.API_PREFIX)
app.include_router(maintenance_router, prefix=settings.API_PREFIX)
app.include_router(occupancy_router, prefix=settings.API_PREFIX)
app.include_router(security_router, prefix=settings.API_PREFIX)
app.include_router(cost_optimization_router, prefix=settings.API_PREFIX)
app.include_router(orchestration_router, prefix=settings.API_PREFIX)
app.include_router(intelligence_router, prefix=settings.API_PREFIX)
app.include_router(reports_router, prefix=settings.API_PREFIX)


@app.get("/")
def root():
    return {
        "message": "Welcome to Agentic FacilityOps AI Platform API",
        "docs_url": "/docs",
        "health_check": f"{settings.API_PREFIX}/health"
    }


if __name__ == "__main__":
    import os
    import uvicorn

    port = int(os.environ.get("PORT", 10000))

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=port
    )

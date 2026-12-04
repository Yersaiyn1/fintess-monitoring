"""API registry (all endpoints live under /api/v1).

To add a feature/phase: create app/api/v1/<feature>.py with its own APIRouter
and add ONE line below.
"""
from fastapi import APIRouter

from app.api.v1 import admin, analytics, auth, connections, dashboard, notifications, sync, trainer, trainer_applications, workouts

from app.api.v1 import access_history

api_router = APIRouter()
api_router.include_router(access_history.router, prefix="/access-history", tags=["access history"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["notifications"])

# Baseline + Phase 1 (auth, dashboard)
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(dashboard.router, tags=["dashboard"])
api_router.include_router(sync.router, prefix="/sync", tags=["sync"])
api_router.include_router(trainer.router, prefix="/trainer", tags=["trainer"])
api_router.include_router(connections.router, prefix="/connections", tags=["trainer connections"])
api_router.include_router(trainer_applications.router, prefix="/trainer-applications", tags=["trainer applications"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])

# Phase 2 — Activity Tracking
api_router.include_router(workouts.router, prefix="/workouts", tags=["workouts"])  # Phase 3 adds list/details here
# Phase 3 — History & Analytics
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])

# Phase 4 — Goals & Settings:      goals.router (/goals), settings.router (/settings)

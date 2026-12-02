"""Administrator-only review of trainer applications and their private documents."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_admin
from app.core.config import settings
from app.db.session import get_db
from app.models.trainer import Trainer
from app.models.trainer_application import TrainerApplication
from app.models.user import User
from app.schemas.trainer_application import ApplicationDecision, TrainerApplicationResponse

router = APIRouter()


@router.get("/trainer-applications", response_model=list[TrainerApplicationResponse])
async def list_trainer_applications(
    _: User = Depends(get_current_admin), db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(TrainerApplication).where(TrainerApplication.status == "pending")
        .order_by(TrainerApplication.submitted_at.asc())
    )
    return result.scalars().all()


@router.get("/trainer-applications/{application_id}/documents/{document_id}")
async def get_application_document(
    application_id: int,
    document_id: str,
    _: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    application = await db.get(TrainerApplication, application_id)
    metadata = next((doc for doc in (application.documents if application else [])
                     if doc.get("document_id") == document_id), None)
    if metadata is None:
        raise HTTPException(404, "Document not found.")
    directory = settings.TRAINER_APPLICATIONS_DIR
    path = (directory / metadata["stored_name"]).resolve()
    if not path.is_file():
        directory = settings.LEGACY_TRAINER_APPLICATIONS_DIR
        path = (directory / metadata["stored_name"]).resolve()
    if path.parent != directory.resolve() or not path.is_file():
        raise HTTPException(404, "Document file is unavailable.")
    return FileResponse(path, media_type=metadata["content_type"], filename=metadata["filename"])


@router.post("/trainer-applications/{application_id}/approve", response_model=TrainerApplicationResponse)
async def approve_trainer_application(
    application_id: int,
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    application = await db.get(TrainerApplication, application_id)
    if application is None or application.status != "pending":
        raise HTTPException(404, "Pending application not found.")
    existing = await db.execute(select(Trainer.trainer_id).where(
        (func.lower(Trainer.email) == application.email.lower()) |
        (func.lower(Trainer.qualification_reference) == application.qualification_reference.lower())
    ).limit(1))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(409, "A trainer account already uses this email or qualification reference.")
    if not application.password_hash:
        raise HTTPException(409, "Application has no password hash; the applicant must reapply.")
    db.add(Trainer(
        full_name=application.full_name,
        email=application.email,
        training_focus=application.training_focus,
        qualification_reference=application.qualification_reference,
        password_hash=application.password_hash,
    ))
    application.password_hash = None
    application.status = "approved"
    application.reviewed_at = datetime.now(timezone.utc)
    application.reviewed_by_user_id = admin.user_id
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "A trainer account was created concurrently; refresh the application list.")
    await db.refresh(application)
    return application


@router.post("/trainer-applications/{application_id}/reject", response_model=TrainerApplicationResponse)
async def reject_trainer_application(
    application_id: int,
    decision: ApplicationDecision,
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    application = await db.get(TrainerApplication, application_id)
    if application is None or application.status != "pending":
        raise HTTPException(404, "Pending application not found.")
    application.status = "rejected"
    application.password_hash = None
    application.reviewed_at = datetime.now(timezone.utc)
    application.reviewed_by_user_id = admin.user_id
    application.rejection_reason = (decision.reason or "").strip()[:1000] or None
    await db.commit()
    await db.refresh(application)
    return application

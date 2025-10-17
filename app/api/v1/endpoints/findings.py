from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import db_session
from app.models import catalog
from app.schemas import question as schemas

router = APIRouter(prefix="/findings", tags=["findings"])


@router.get("/", response_model=list[schemas.ScoutFinding])
def list_findings(
    db: Session = Depends(db_session),
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[schemas.ScoutFinding]:
    stmt = (
        select(catalog.ScoutFinding)
        .order_by(catalog.ScoutFinding.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    if status_filter:
        stmt = stmt.where(catalog.ScoutFinding.status == status_filter)

    findings = db.scalars(stmt).all()
    return [schemas.ScoutFinding.model_validate(f) for f in findings]


@router.get("/runs", response_model=list[schemas.ScoutRun])
def list_runs(db: Session = Depends(db_session)) -> list[schemas.ScoutRun]:
    stmt = select(catalog.ScoutRun).options(selectinload(catalog.ScoutRun.findings))
    runs = db.scalars(stmt).all()
    return [schemas.ScoutRun.model_validate(run) for run in runs]


@router.patch("/{finding_id}", response_model=schemas.ScoutFinding)
def update_finding(
    finding_id: int,
    payload: schemas.ScoutFindingStatusUpdate,
    db: Session = Depends(db_session),
) -> schemas.ScoutFinding:
    finding = db.get(catalog.ScoutFinding, finding_id)
    if not finding:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Finding not found")

    finding.status = payload.status
    if payload.notes:
        existing_metadata = finding.metadata_json or {}
        existing_notes = existing_metadata.get("notes", [])
        existing_notes.append(payload.notes)
        existing_metadata["notes"] = existing_notes
        finding.metadata_json = existing_metadata

    db.add(finding)
    db.commit()
    db.refresh(finding)
    return schemas.ScoutFinding.model_validate(finding)

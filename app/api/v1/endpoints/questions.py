from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.api.deps import db_session
from app.models import catalog
from app.schemas import question as schemas

router = APIRouter(prefix="/questions", tags=["questions"])


@router.get("/", response_model=list[schemas.QuestionListItem])
def list_questions(
    db: Session = Depends(db_session),
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[schemas.QuestionListItem]:
    stmt = (
        select(catalog.Question)
        .options(selectinload(catalog.Question.annotation))
        .order_by(catalog.Question.id)
        .limit(limit)
        .offset(offset)
    )
    questions = db.scalars(stmt).all()

    items: list[schemas.QuestionListItem] = []
    for q in questions:
        annotation = q.annotation
        items.append(
            schemas.QuestionListItem(
                id=q.id,
                slug=q.slug,
                question=q.question,
                summary=q.summary,
                review_status=(annotation.review_status if annotation else None),
                tags=(annotation.tags if annotation else None),
            )
        )
    return items


@router.get("/{question_id}", response_model=schemas.Question)
def get_question(question_id: int, db: Session = Depends(db_session)) -> schemas.Question:
    stmt = (
        select(catalog.Question)
        .options(
            selectinload(catalog.Question.sources),
            selectinload(catalog.Question.sections).selectinload(catalog.ChallengeSection.sources),
            selectinload(catalog.Question.summary_rows).selectinload(catalog.ChallengeSummary.sources),
            selectinload(catalog.Question.limiting_factors).selectinload(catalog.LimitingFactor.sources),
            selectinload(catalog.Question.annotation),
        )
        .where(catalog.Question.id == question_id)
    )
    question = db.scalars(stmt).first()
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")
    return schemas.Question.model_validate(question)


@router.patch("/{question_id}/annotation", response_model=schemas.QuestionAnnotation)
def upsert_annotation(
    question_id: int,
    payload: schemas.QuestionAnnotationUpdate,
    db: Session = Depends(db_session),
) -> schemas.QuestionAnnotation:
    question = db.get(catalog.Question, question_id)
    if not question:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found")

    annotation = question.annotation or catalog.QuestionAnnotation(question=question)
    if payload.reviewer is not None:
        annotation.reviewer = payload.reviewer
    if payload.review_status is not None:
        annotation.review_status = payload.review_status
    if payload.tags is not None:
        annotation.tags = payload.tags
    if payload.notes is not None:
        annotation.notes = payload.notes

    db.add(annotation)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    db.refresh(annotation)
    return schemas.QuestionAnnotation.model_validate(annotation)

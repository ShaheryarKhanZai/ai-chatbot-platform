import os
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models.knowledge import Chunk, Document, DocumentStatus, KnowledgeBase, SourceType
from app.schemas.knowledge import (
    DocumentListResponse,
    DocumentResponse,
    KnowledgeBaseCreate,
    KnowledgeBaseResponse,
)
from app.services.document_service import ingest_document

router = APIRouter(prefix="/knowledge-bases", tags=["Knowledge Base"])

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt", "md", "markdown", "csv"}


@router.post("", response_model=KnowledgeBaseResponse, status_code=status.HTTP_201_CREATED)
async def create_knowledge_base(
    payload: KnowledgeBaseCreate,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    kb = KnowledgeBase(org_id=current.org_id, name=payload.name, description=payload.description)
    db.add(kb)
    await db.commit()
    await db.refresh(kb)
    return KnowledgeBaseResponse(
        id=kb.id, name=kb.name, description=kb.description, document_count=0, created_at=kb.created_at
    )


@router.get("", response_model=list[KnowledgeBaseResponse])
async def list_knowledge_bases(
    current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(KnowledgeBase, func.count(Document.id))
        .outerjoin(Document, Document.kb_id == KnowledgeBase.id)
        .where(KnowledgeBase.org_id == current.org_id)
        .group_by(KnowledgeBase.id)
    )
    return [
        KnowledgeBaseResponse(
            id=kb.id, name=kb.name, description=kb.description, document_count=count, created_at=kb.created_at
        )
        for kb, count in result.all()
    ]


async def _get_owned_kb(db: AsyncSession, kb_id: uuid.UUID, org_id: uuid.UUID) -> KnowledgeBase:
    kb = await db.get(KnowledgeBase, kb_id)
    if kb is None or kb.org_id != org_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Knowledge base not found")
    return kb


@router.post(
    "/{kb_id}/documents", response_model=DocumentResponse, status_code=status.HTTP_202_ACCEPTED
)
async def upload_document(
    kb_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _get_owned_kb(db, kb_id, current.org_id)

    extension = (file.filename or "").rsplit(".", 1)[-1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            f"Unsupported file type .{extension}. Allowed: {sorted(ALLOWED_EXTENSIONS)}",
        )

    file_bytes = await file.read()
    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > settings.MAX_UPLOAD_MB:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            f"File is {size_mb:.1f}MB, exceeds the {settings.MAX_UPLOAD_MB}MB limit",
        )

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    stored_name = f"{uuid.uuid4()}.{extension}"
    stored_path = os.path.join(settings.UPLOAD_DIR, stored_name)
    with open(stored_path, "wb") as f:
        f.write(file_bytes)

    document = Document(
        kb_id=kb_id,
        org_id=current.org_id,
        title=file.filename or stored_name,
        source_type=SourceType.UPLOAD,
        source_uri=stored_path,
        file_type=extension,
        status=DocumentStatus.PENDING,
    )
    db.add(document)
    await db.commit()
    await db.refresh(document)

    background_tasks.add_task(ingest_document, document.id, file_bytes, extension)

    return DocumentResponse(
        id=document.id,
        title=document.title,
        source_type=document.source_type.value,
        file_type=document.file_type,
        status=document.status.value,
        version=document.version,
        error_message=document.error_message,
        chunk_count=0,
        created_at=document.created_at,
    )


@router.get("/{kb_id}/documents", response_model=DocumentListResponse)
async def list_documents(
    kb_id: uuid.UUID, current: CurrentUser = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    await _get_owned_kb(db, kb_id, current.org_id)
    result = await db.execute(
        select(Document, func.count(Chunk.id))
        .outerjoin(Chunk, Chunk.document_id == Document.id)
        .where(Document.kb_id == kb_id)
        .group_by(Document.id)
        .order_by(Document.created_at.desc())
    )
    rows = result.all()
    items = [
        DocumentResponse(
            id=doc.id,
            title=doc.title,
            source_type=doc.source_type.value,
            file_type=doc.file_type,
            status=doc.status.value,
            version=doc.version,
            error_message=doc.error_message,
            chunk_count=count,
            created_at=doc.created_at,
        )
        for doc, count in rows
    ]
    return DocumentListResponse(items=items, total=len(items))


@router.delete("/{kb_id}/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    kb_id: uuid.UUID,
    document_id: uuid.UUID,
    current: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _get_owned_kb(db, kb_id, current.org_id)
    document = await db.get(Document, document_id)
    if document is None or document.kb_id != kb_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    await db.delete(document)  # cascades to chunks
    await db.commit()

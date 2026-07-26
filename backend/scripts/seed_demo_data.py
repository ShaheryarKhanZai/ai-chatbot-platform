"""
Seeds a demo organization so a fresh `docker compose up` has something to
click around immediately: an admin login, a knowledge base, and two short
sample documents (ingested through the real pipeline, not fixtures).

Usage (from the backend container or a local venv with DATABASE_URL set):
    python -m scripts.seed_demo_data
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.models.knowledge import Document, DocumentStatus, KnowledgeBase, SourceType
from app.models.user import Organization, User, UserRole
from app.services.document_service import ingest_document

DEMO_ORG_NAME = "Acme Corp (Demo)"
DEMO_EMAIL = "admin@acme-demo.test"
DEMO_PASSWORD = "demo-password-123"

SAMPLE_DOCS = {
    "refund-policy.md": (
        "# Refund Policy\n\n"
        "Customers may request a full refund within 30 days of purchase, provided the "
        "product is unused and in its original packaging. Refunds are processed to the "
        "original payment method within 5-7 business days. Digital products are refundable "
        "within 14 days if the download has not been accessed. To start a refund, email "
        "support@acme-demo.test with your order number."
    ),
    "shipping-faq.md": (
        "# Shipping FAQ\n\n"
        "Standard shipping takes 3-5 business days within the continental US and 7-14 "
        "business days internationally. Express shipping (1-2 business days) is available "
        "at checkout for an additional fee. We ship via UPS and USPS. Once your order "
        "ships, you'll receive a tracking number by email. We do not currently ship to "
        "PO boxes for express orders."
    ),
}


async def seed():
    async with AsyncSessionLocal() as db:
        existing = await db.get(User, None)  # no-op, keeps type checkers happy

        from sqlalchemy import select

        result = await db.execute(select(User).where(User.email == DEMO_EMAIL))
        if result.scalar_one_or_none() is not None:
            print(f"Demo org already exists ({DEMO_EMAIL}). Skipping seed.")
            return

        org = Organization(name=DEMO_ORG_NAME, slug="acme-demo")
        db.add(org)
        await db.flush()

        user = User(
            org_id=org.id,
            email=DEMO_EMAIL,
            hashed_password=hash_password(DEMO_PASSWORD),
            full_name="Demo Admin",
            role=UserRole.ADMIN,
        )
        db.add(user)

        kb = KnowledgeBase(org_id=org.id, name="Support Docs", description="Seeded demo knowledge base")
        db.add(kb)
        await db.flush()

        doc_ids_and_bytes = []
        for filename, content in SAMPLE_DOCS.items():
            doc = Document(
                kb_id=kb.id,
                org_id=org.id,
                title=filename,
                source_type=SourceType.UPLOAD,
                source_uri=f"seed://{filename}",
                file_type="md",
                status=DocumentStatus.PENDING,
            )
            db.add(doc)
            await db.flush()
            doc_ids_and_bytes.append((doc.id, content.encode("utf-8")))

        await db.commit()

        print(f"Created org '{DEMO_ORG_NAME}', admin '{DEMO_EMAIL}' / '{DEMO_PASSWORD}', KB '{kb.id}'.")
        print("Ingesting sample documents (this loads the embedding model, may take a minute)...")

        for doc_id, file_bytes in doc_ids_and_bytes:
            await ingest_document(doc_id, file_bytes, "md")

        print("Done. Sign in at the frontend with the credentials above.")


if __name__ == "__main__":
    asyncio.run(seed())

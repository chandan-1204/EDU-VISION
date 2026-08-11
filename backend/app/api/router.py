"""
app/api/router.py
-----------------
Central API router.
"""

from fastapi import APIRouter

from app.api.auth.router import router as auth_router
from app.api.admin.router import router as admin_router
from app.api.rag.router import router as rag_router
from app.api.rag.upload_router import router as rag_upload_router
from app.api.documents.router import router as documents_router

api_router = APIRouter()

# Authentication
api_router.include_router(auth_router)

# Admin
api_router.include_router(admin_router)
# RAG
api_router.include_router(rag_router)
api_router.include_router(rag_upload_router)
# Documents
api_router.include_router(documents_router)
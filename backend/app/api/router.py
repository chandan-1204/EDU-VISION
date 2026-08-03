"""
app/api/router.py
-----------------
Central API router.
"""

from fastapi import APIRouter

from app.api.auth.router import router as auth_router
from app.api.admin.router import router as admin_router

api_router = APIRouter()

# Authentication
api_router.include_router(auth_router)

# Admin
api_router.include_router(admin_router)
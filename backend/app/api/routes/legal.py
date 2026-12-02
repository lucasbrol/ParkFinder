"""Textos legais públicos (Política de Privacidade)."""
from fastapi import APIRouter

from app.services.privacy_service import PrivacyPolicy, privacy_policy

router = APIRouter(prefix="/legal", tags=["privacidade"])


@router.get("/privacy", response_model=PrivacyPolicy)
async def get_privacy_policy():
    """Política de Privacidade vigente. O app pede novo aceite quando a versão muda."""
    return privacy_policy()

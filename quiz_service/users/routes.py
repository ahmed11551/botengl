from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from utils.database.engine import get_session
from .schemas import UserInfo
from .services import get_user_info

from ..core.dependencies import get_current_user
from utils.database.models import User
from utils.services.sel_s3 import SelectelS3

router = APIRouter(prefix="/api/users", tags=["Users"])


@router.get(
    "/me",
    response_model=UserInfo,
    summary="Get current user info",
    description="Get current user info",
)
async def me_info(
    session: AsyncSession = Depends(get_session),
    current_user: User = Depends(get_current_user),
    selectel_s3: SelectelS3 = Depends(),
):
    # Get user info for the current user using their user_id.
    user_id = current_user.user_id
    info = await get_user_info(session, user_id, selectel_s3)
    if not info:
        raise HTTPException(status_code=404, detail="User not found")
    return info


@router.get(
    "/{user_id}",
    response_model=UserInfo,
    summary="Get user info",
    description="Get user info",
)
async def user_info(
    user_id: int,
    session: AsyncSession = Depends(get_session),
    selectel_s3: SelectelS3 = Depends(),
):
    info = await get_user_info(session, user_id, selectel_s3)
    if not info:
        raise HTTPException(status_code=404, detail="User not found")
    return info

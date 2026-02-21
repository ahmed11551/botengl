from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from utils.database.engine import get_session
from .schemas import LevelsResponse, CategoriesResponse
from .services import get_categories_by_level, get_all_levels, get_level_category_words

from ..core.dependencies import get_current_user
from utils.database.models import User
from utils.services.sel_s3 import SelectelS3


from typing import List, Dict

router = APIRouter(prefix="/api/common", tags=["Commons"])


def get_selectel_s3():
    return SelectelS3()

@router.get("/levels/{level_id}/categories/{category_id}/words", response_model=None)
async def levelCategoryWords(
    level_id: int,
    category_id: int,
    session: AsyncSession = Depends(get_session),
) -> List[Dict]:
    return await get_level_category_words(level_id, category_id, session)

@router.get("/levels", response_model=LevelsResponse)
async def levels(
    session: AsyncSession = Depends(get_session), selectel_s3: SelectelS3 = Depends()
):
    levels = await get_all_levels(session, selectel_s3)
    return {"levels": levels}


# Получить категории по уровню
@router.get("/levels/{level_id}/categories", response_model=CategoriesResponse)
async def categories(
    level_id: int,
    session: AsyncSession = Depends(get_session),
    selectel_s3: SelectelS3 = Depends(),
):
    categories = await get_categories_by_level(session, level_id, selectel_s3)
    return {"categories": categories}

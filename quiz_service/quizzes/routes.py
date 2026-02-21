from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from utils.database.engine import get_session
from .schemas import QuizRequest, RepeatQuizRequest, AnswerRequest, QuizResponse
from .services import generate_quiz, repeat_quiz, save_learned_words
from utils.database.models import User
from ..core.dependencies import get_current_user
from utils.services.sel_s3 import SelectelS3

router = APIRouter(prefix="/api/quizzes", tags=["Quizzes"])


def get_selectel_s3():
    return SelectelS3()


@router.post("/new", response_model=QuizResponse)
async def make_quiz(
    category_id: int,
    level_id: int,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    selectel_s3: SelectelS3 = Depends(),
):
    questions = await generate_quiz(session, category_id, level_id, selectel_s3)
    return {"questions": questions}


@router.post("/repeat", response_model=QuizResponse)
async def repeat_quiz_route(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    selectel_s3: SelectelS3 = Depends(),
):
    questions = await repeat_quiz(session, current_user.user_id, selectel_s3)
    return {"questions": questions}


@router.post("/answers")
async def save_answers(
    request: AnswerRequest,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    await save_learned_words(session, current_user.id, request.word_ids)
    return {"success": True}

from pydantic import BaseModel
from typing import List


class LevelSchema(BaseModel):
    id: int
    level_name: str
    photo_url: str

    class Config:
        from_attributes = True


class CategorySchema(BaseModel):
    id: int
    name: str
    photo_url: str


# Если нужно возвращать список категорий:
class CategoriesResponse(BaseModel):
    categories: List[CategorySchema]


# Если нужно возвращать уровни:
class LevelSchema(BaseModel):
    id: int
    level_name: str
    photo_url: str


class LevelsResponse(BaseModel):
    levels: List[LevelSchema]

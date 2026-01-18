from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_postgresql_db
from app.repositories.cat_repository import CatRepository
from app.schemas.cat import CatCreate, CatResponse, CatUpdate
from app.services.breed_validation_service import BreedValidationService
from app.services.cat_service import CatService

router = APIRouter(prefix="/cats", tags=["cats"])


def get_cat_service(db: AsyncSession = Depends(get_postgresql_db)) -> CatService:
    cat_repository = CatRepository(db)
    breed_validation_service = BreedValidationService()
    return CatService(cat_repository, breed_validation_service)


@router.post("", response_model=CatResponse, status_code=201)
async def create_cat(
    cat_data: CatCreate,
    cat_service: CatService = Depends(get_cat_service),
):
    return await cat_service.create_cat(cat_data)


@router.get("", response_model=list[CatResponse])
async def get_cats(
    cat_service: CatService = Depends(get_cat_service),
):
    return await cat_service.get_all_cats()


@router.get("/{cat_id}", response_model=CatResponse)
async def get_cat(
    cat_id: int,
    cat_service: CatService = Depends(get_cat_service),
):
    return await cat_service.get_cat(cat_id)


@router.patch("/{cat_id}", response_model=CatResponse)
async def update_cat_partial(
    cat_id: int,
    cat_data: CatUpdate,
    cat_service: CatService = Depends(get_cat_service),
):
    return await cat_service.update_cat(cat_id, cat_data)


@router.put("/{cat_id}", response_model=CatResponse)
async def update_cat_full(
    cat_id: int,
    cat_data: CatUpdate,
    cat_service: CatService = Depends(get_cat_service),
):
    return await cat_service.update_cat(cat_id, cat_data)


@router.delete("/{cat_id}", status_code=204)
async def delete_cat(
    cat_id: int,
    cat_service: CatService = Depends(get_cat_service),
):
    await cat_service.delete_cat(cat_id)

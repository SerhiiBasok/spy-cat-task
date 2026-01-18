from decimal import Decimal

from app.db.models import SpyCat
from app.exceptions import ConflictException, NotFoundException
from app.repositories.cat_repository import CatRepository
from app.schemas.cat import CatCreate, CatUpdate, CatResponse
from app.services.breed_validation_service import BreedValidationService


class CatService:
    def __init__(
        self,
        cat_repository: CatRepository,
        breed_validation_service: BreedValidationService,
    ):
        self.cat_repository = cat_repository
        self.breed_validation_service = breed_validation_service

    async def create_cat(self, cat_data: CatCreate) -> CatResponse:
        await self.breed_validation_service.validate_breed(cat_data.breed)

        cat = SpyCat(
            name=cat_data.name,
            years_of_experience=cat_data.years_of_experience,
            breed=cat_data.breed,
            salary=cat_data.salary,
        )

        cat = await self.cat_repository.create(cat)
        return CatResponse.model_validate(cat)

    async def get_cat(self, cat_id: int) -> CatResponse:
        cat = await self.cat_repository.get_by_id(cat_id)
        if not cat:
            raise NotFoundException(f"Cat with id {cat_id} not found")
        return CatResponse.model_validate(cat)

    async def get_all_cats(self) -> list[CatResponse]:
        cats = await self.cat_repository.get_all()
        return [CatResponse.model_validate(cat) for cat in cats]

    async def update_cat(self, cat_id: int, cat_data: CatUpdate) -> CatResponse:
        cat = await self.cat_repository.get_by_id(cat_id)
        if not cat:
            raise NotFoundException(f"Cat with id {cat_id} not found")

        cat.salary = cat_data.salary
        cat = await self.cat_repository.update(cat)
        return CatResponse.model_validate(cat)

    async def delete_cat(self, cat_id: int) -> None:
        cat = await self.cat_repository.get_by_id(cat_id)
        if not cat:
            raise NotFoundException(f"Cat with id {cat_id} not found")

        if cat.has_active_mission:
            raise ConflictException(
                "Cannot delete cat with an active mission. Complete or reassign the mission first."
            )

        await self.cat_repository.delete(cat)

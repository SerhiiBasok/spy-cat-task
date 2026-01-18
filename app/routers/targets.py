from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_postgresql_db
from app.repositories.mission_repository import MissionRepository
from app.repositories.target_repository import TargetRepository
from app.schemas.target import TargetResponse, TargetUpdate
from app.services.target_service import TargetService

router = APIRouter(prefix="/targets", tags=["targets"])


def get_target_service(
    db: AsyncSession = Depends(get_postgresql_db),
) -> TargetService:
    target_repository = TargetRepository(db)
    mission_repository = MissionRepository(db)
    return TargetService(target_repository, mission_repository)


@router.patch("/{target_id}", response_model=TargetResponse)
async def update_target(
    target_id: int,
    target_data: TargetUpdate,
    target_service: TargetService = Depends(get_target_service),
):
    return await target_service.update_target(target_id, target_data)

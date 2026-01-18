from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_postgresql_db
from app.repositories.cat_repository import CatRepository
from app.repositories.mission_repository import MissionRepository
from app.schemas.mission import MissionAssign, MissionCreate, MissionResponse
from app.services.mission_service import MissionService

router = APIRouter(prefix="/missions", tags=["missions"])


def get_mission_service(
    db: AsyncSession = Depends(get_postgresql_db),
) -> MissionService:
    mission_repository = MissionRepository(db)
    cat_repository = CatRepository(db)
    return MissionService(mission_repository, cat_repository)


@router.post("", response_model=MissionResponse, status_code=201)
async def create_mission(
    mission_data: MissionCreate,
    mission_service: MissionService = Depends(get_mission_service),
):
    return await mission_service.create_mission(mission_data)


@router.get("", response_model=list[MissionResponse])
async def get_missions(
    mission_service: MissionService = Depends(get_mission_service),
):
    return await mission_service.get_all_missions()


@router.get("/{mission_id}", response_model=MissionResponse)
async def get_mission(
    mission_id: int,
    mission_service: MissionService = Depends(get_mission_service),
):
    return await mission_service.get_mission(mission_id)


@router.patch("/{mission_id}/assign", response_model=MissionResponse)
async def assign_mission(
    mission_id: int,
    assignment: MissionAssign,
    mission_service: MissionService = Depends(get_mission_service),
):
    return await mission_service.assign_mission(mission_id, assignment)


@router.patch("/{mission_id}/complete", response_model=MissionResponse)
async def complete_mission(
    mission_id: int,
    mission_service: MissionService = Depends(get_mission_service),
):
    return await mission_service.complete_mission(mission_id)


@router.delete("/{mission_id}", status_code=204)
async def delete_mission(
    mission_id: int,
    mission_service: MissionService = Depends(get_mission_service),
):
    await mission_service.delete_mission(mission_id)

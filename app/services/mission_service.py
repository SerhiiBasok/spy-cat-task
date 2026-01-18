from app.db.models import Mission, Target
from app.exceptions import ConflictException, NotFoundException, ValidationException
from app.repositories.cat_repository import CatRepository
from app.repositories.mission_repository import MissionRepository
from app.schemas.mission import MissionAssign, MissionCreate, MissionResponse


class MissionService:
    def __init__(
        self,
        mission_repository: MissionRepository,
        cat_repository: CatRepository,
    ):
        self.mission_repository = mission_repository
        self.cat_repository = cat_repository

    async def create_mission(self, mission_data: MissionCreate) -> MissionResponse:
        if not (1 <= len(mission_data.targets) <= 3):
            raise ValidationException("Mission must have between 1 and 3 targets")

        mission = Mission(is_completed=False, targets=[])
        for target_data in mission_data.targets:
            target = Target(
                name=target_data.name,
                country=target_data.country,
                notes=target_data.notes,
                is_completed=False,
            )
            mission.targets.append(target)

        mission = await self.mission_repository.create(mission)
        return MissionResponse.model_validate(mission)

    async def get_mission(self, mission_id: int) -> MissionResponse:
        mission = await self.mission_repository.get_by_id(mission_id)
        if not mission:
            raise NotFoundException(f"Mission with id {mission_id} not found")
        return MissionResponse.model_validate(mission)

    async def get_all_missions(self) -> list[MissionResponse]:
        missions = await self.mission_repository.get_all()
        return [MissionResponse.model_validate(mission) for mission in missions]

    async def assign_mission(
        self, mission_id: int, assignment: MissionAssign
    ) -> MissionResponse:
        mission = await self.mission_repository.get_by_id(mission_id)
        if not mission:
            raise NotFoundException(f"Mission with id {mission_id} not found")

        if mission.is_completed:
            raise ConflictException("Cannot assign a completed mission")

        cat = await self.cat_repository.get_by_id(assignment.cat_id)
        if not cat:
            raise NotFoundException(f"Cat with id {assignment.cat_id} not found")

        if cat.has_active_mission:
            raise ConflictException(
                f"Cat {cat.name} already has an active mission. Complete it before assigning a new one."
            )

        mission.cat_id = assignment.cat_id
        mission = await self.mission_repository.update(mission)
        return MissionResponse.model_validate(mission)

    async def delete_mission(self, mission_id: int) -> None:
        mission = await self.mission_repository.get_by_id(mission_id)
        if not mission:
            raise NotFoundException(f"Mission with id {mission_id} not found")

        if mission.cat_id is not None:
            raise ConflictException(
                "Cannot delete an assigned mission. Unassign it first or complete it."
            )

        await self.mission_repository.delete(mission)

    async def complete_mission(self, mission_id: int) -> MissionResponse:
        """Manually mark mission as completed."""
        mission = await self.mission_repository.get_by_id(mission_id)
        if not mission:
            raise NotFoundException(f"Mission with id {mission_id} not found")

        if mission.is_completed:
            raise ConflictException("Mission is already completed")

        mission.is_completed = True
        mission = await self.mission_repository.update(mission)
        return MissionResponse.model_validate(mission)
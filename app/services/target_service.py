from app.exceptions import ConflictException, NotFoundException, ValidationException
from app.repositories.mission_repository import MissionRepository
from app.repositories.target_repository import TargetRepository
from app.schemas.target import TargetResponse, TargetUpdate


class TargetService:
    def __init__(
        self,
        target_repository: TargetRepository,
        mission_repository: MissionRepository,
    ):
        self.target_repository = target_repository
        self.mission_repository = mission_repository

    async def update_target(
        self, target_id: int, target_data: TargetUpdate
    ) -> TargetResponse:
        target = await self.target_repository.get_by_id(target_id)
        if not target:
            raise NotFoundException(f"Target with id {target_id} not found")

        mission = target.mission

        # Handle notes update - 409 if target/mission completed
        if target_data.notes is not None:
            if not target.notes_editable:
                raise ConflictException(
                    "Cannot update notes: target or mission is already completed"
                )
            target.notes = target_data.notes

        # Handle completion status update
        if target_data.is_completed is not None:
            # Cannot modify target if mission is already completed
            if mission.is_completed:
                raise ConflictException(
                    "Cannot update target: mission is already completed"
                )
            # Cannot uncomplete a target once completed (one-way transition)
            if target.is_completed and not target_data.is_completed:
                raise ValidationException(
                    "Cannot uncomplete a target once it has been completed"
                )
            target.is_completed = target_data.is_completed

        # Perform atomic update: target and mission completion check
        await self.target_repository.update_without_commit(target)

        # Auto-complete mission when all targets done
        if mission:
            all_completed = await mission.all_targets_completed(self.target_repository.db)
            if all_completed and not mission.is_completed:
                mission.is_completed = True

        # Commit all changes atomically
        await self.target_repository.commit()
        await self.target_repository.refresh(target)

        return TargetResponse.model_validate(target)
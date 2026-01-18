"""Tests for business rule enforcement."""
import pytest
from httpx import AsyncClient


class TestOneActiveMissionPerCat:
    """Tests for 'one cat can have only one active mission' rule."""

    async def test_cat_cannot_have_two_active_missions(
        self,
        client: AsyncClient,
        valid_cat_data: dict,
        valid_mission_data: dict,
        mock_breed_validation
    ):
        """Test cat cannot be assigned to second mission while first is active."""
        # Create cat
        cat_response = await client.post("/cats", json=valid_cat_data)
        cat_id = cat_response.json()["id"]

        # Create and assign first mission
        mission1_response = await client.post("/missions", json=valid_mission_data)
        mission1_id = mission1_response.json()["id"]
        await client.patch(f"/missions/{mission1_id}/assign", json={"cat_id": cat_id})

        # Create second mission
        mission2_response = await client.post("/missions", json=valid_mission_data)
        mission2_id = mission2_response.json()["id"]

        # Try to assign second mission
        response = await client.patch(
            f"/missions/{mission2_id}/assign",
            json={"cat_id": cat_id}
        )

        assert response.status_code == 409
        assert "already has an active mission" in response.json()["detail"]

    @pytest.mark.skip(reason="Requires PostgreSQL partial unique index; SQLite doesn't support this")
    async def test_cat_can_have_new_mission_after_previous_completed(
        self,
        client: AsyncClient,
        valid_cat_data: dict,
        single_target_mission_data: dict,
        mock_breed_validation
    ):
        """Test cat can be assigned new mission after previous one is completed.

        NOTE: This test requires PostgreSQL because it relies on partial unique index
        (ix_unique_active_mission_per_cat) which only enforces uniqueness for active missions.
        SQLite doesn't support partial indexes, so this test is skipped in CI with SQLite.
        """
        # Create cat
        cat_response = await client.post("/cats", json=valid_cat_data)
        cat_id = cat_response.json()["id"]

        # Create, assign, and complete first mission
        mission1_response = await client.post("/missions", json=single_target_mission_data)
        mission1_id = mission1_response.json()["id"]
        target1_id = mission1_response.json()["targets"][0]["id"]

        await client.patch(f"/missions/{mission1_id}/assign", json={"cat_id": cat_id})
        await client.patch(f"/targets/{target1_id}", json={"is_completed": True})

        # Verify first mission is completed
        mission1 = await client.get(f"/missions/{mission1_id}")
        assert mission1.json()["is_completed"] is True

        # Create and assign second mission
        mission2_response = await client.post("/missions", json=single_target_mission_data)
        mission2_id = mission2_response.json()["id"]

        response = await client.patch(
            f"/missions/{mission2_id}/assign",
            json={"cat_id": cat_id}
        )

        assert response.status_code == 200
        assert response.json()["cat_id"] == cat_id


class TestMissionDeletionRules:
    """Tests for mission deletion business rules."""

    async def test_unassigned_mission_can_be_deleted(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test unassigned mission can be deleted."""
        mission_response = await client.post("/missions", json=valid_mission_data)
        mission_id = mission_response.json()["id"]

        response = await client.delete(f"/missions/{mission_id}")

        assert response.status_code == 204

    async def test_assigned_mission_cannot_be_deleted(
        self,
        client: AsyncClient,
        valid_cat_data: dict,
        valid_mission_data: dict,
        mock_breed_validation
    ):
        """Test assigned mission cannot be deleted."""
        # Create cat and mission
        cat_response = await client.post("/cats", json=valid_cat_data)
        cat_id = cat_response.json()["id"]

        mission_response = await client.post("/missions", json=valid_mission_data)
        mission_id = mission_response.json()["id"]

        # Assign mission
        await client.patch(f"/missions/{mission_id}/assign", json={"cat_id": cat_id})

        # Try to delete
        response = await client.delete(f"/missions/{mission_id}")

        assert response.status_code == 409


class TestTargetCountValidation:
    """Tests for target count validation (1-3 targets per mission)."""

    async def test_mission_with_zero_targets_rejected(self, client: AsyncClient):
        """Test mission with 0 targets is rejected."""
        response = await client.post("/missions", json={"targets": []})

        assert response.status_code == 422

    async def test_mission_with_one_target_accepted(
        self, client: AsyncClient, single_target_mission_data: dict
    ):
        """Test mission with 1 target is accepted."""
        response = await client.post("/missions", json=single_target_mission_data)

        assert response.status_code == 201
        assert len(response.json()["targets"]) == 1

    async def test_mission_with_three_targets_accepted(
        self, client: AsyncClient, max_targets_mission_data: dict
    ):
        """Test mission with 3 targets is accepted."""
        response = await client.post("/missions", json=max_targets_mission_data)

        assert response.status_code == 201
        assert len(response.json()["targets"]) == 3

    async def test_mission_with_four_targets_rejected(self, client: AsyncClient):
        """Test mission with 4 targets is rejected."""
        data = {
            "targets": [
                {"name": f"Target {i}", "country": "Country", "notes": ""}
                for i in range(4)
            ]
        }
        response = await client.post("/missions", json=data)

        assert response.status_code == 422


class TestNotesImmutability:
    """Tests for notes immutability after completion."""

    async def test_notes_cannot_be_updated_after_target_completed(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test notes cannot be updated after target is completed."""
        # Create mission
        mission_response = await client.post("/missions", json=valid_mission_data)
        target_id = mission_response.json()["targets"][0]["id"]

        # Complete target
        await client.patch(f"/targets/{target_id}", json={"is_completed": True})

        # Try to update notes
        response = await client.patch(
            f"/targets/{target_id}",
            json={"notes": "New notes"}
        )

        assert response.status_code == 409

    async def test_notes_cannot_be_updated_after_mission_completed(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test notes cannot be updated after mission is completed."""
        # Create mission
        mission_response = await client.post("/missions", json=valid_mission_data)
        mission_id = mission_response.json()["id"]
        target = mission_response.json()["targets"][0]

        # Complete mission (not via targets)
        await client.patch(f"/missions/{mission_id}/complete")

        # Try to update notes on uncompleted target
        response = await client.patch(
            f"/targets/{target['id']}",
            json={"notes": "New notes"}
        )

        assert response.status_code == 409


class TestCatDeletionWithMission:
    """Tests for cat deletion rules with missions."""

    async def test_cat_with_active_mission_cannot_be_deleted(
        self,
        client: AsyncClient,
        valid_cat_data: dict,
        valid_mission_data: dict,
        mock_breed_validation
    ):
        """Test cat with active mission cannot be deleted."""
        # Create cat and mission
        cat_response = await client.post("/cats", json=valid_cat_data)
        cat_id = cat_response.json()["id"]

        mission_response = await client.post("/missions", json=valid_mission_data)
        mission_id = mission_response.json()["id"]

        # Assign mission
        await client.patch(f"/missions/{mission_id}/assign", json={"cat_id": cat_id})

        # Try to delete cat
        response = await client.delete(f"/cats/{cat_id}")

        assert response.status_code == 409

    async def test_cat_with_completed_mission_can_be_deleted(
        self,
        client: AsyncClient,
        valid_cat_data: dict,
        single_target_mission_data: dict,
        mock_breed_validation
    ):
        """Test cat with only completed missions can be deleted."""
        # Create cat and mission
        cat_response = await client.post("/cats", json=valid_cat_data)
        cat_id = cat_response.json()["id"]

        mission_response = await client.post("/missions", json=single_target_mission_data)
        mission_id = mission_response.json()["id"]
        target_id = mission_response.json()["targets"][0]["id"]

        # Assign and complete mission
        await client.patch(f"/missions/{mission_id}/assign", json={"cat_id": cat_id})
        await client.patch(f"/targets/{target_id}", json={"is_completed": True})

        # Delete cat
        response = await client.delete(f"/cats/{cat_id}")

        assert response.status_code == 204


class TestTargetsOnlyWithMission:
    """Tests ensuring targets belong only to missions."""

    async def test_targets_created_with_mission(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test targets are created together with mission."""
        response = await client.post("/missions", json=valid_mission_data)

        assert response.status_code == 201
        targets = response.json()["targets"]
        assert len(targets) == 2
        for target in targets:
            assert target["mission_id"] == response.json()["id"]

    async def test_targets_deleted_with_mission(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test targets are deleted when mission is deleted (cascade)."""
        mission_response = await client.post("/missions", json=valid_mission_data)
        mission_id = mission_response.json()["id"]
        target_ids = [t["id"] for t in mission_response.json()["targets"]]

        # Delete mission
        await client.delete(f"/missions/{mission_id}")

        # Verify targets are also deleted
        for target_id in target_ids:
            response = await client.patch(
                f"/targets/{target_id}",
                json={"notes": "test"}
            )
            assert response.status_code == 404
"""Tests for Target endpoints."""
import pytest
from httpx import AsyncClient


class TestUpdateTargetNotes:
    """Tests for updating target notes via PATCH /targets/{id}."""

    async def test_update_notes_success(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test successful notes update."""
        # Create mission
        mission_response = await client.post("/missions", json=valid_mission_data)
        target_id = mission_response.json()["targets"][0]["id"]

        # Update notes
        response = await client.patch(
            f"/targets/{target_id}",
            json={"notes": "Updated intelligence report"}
        )

        assert response.status_code == 200
        assert response.json()["notes"] == "Updated intelligence report"

    async def test_update_notes_target_not_found(self, client: AsyncClient):
        """Test updating notes for non-existent target returns 404."""
        response = await client.patch(
            "/targets/99999",
            json={"notes": "Some notes"}
        )

        assert response.status_code == 404

    async def test_update_notes_on_completed_target(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test updating notes on completed target returns 409."""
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
        assert "completed" in response.json()["detail"]

    async def test_update_notes_on_completed_mission(
        self, client: AsyncClient, single_target_mission_data: dict
    ):
        """Test updating notes when mission is completed returns 409."""
        # Create mission with single target
        mission_response = await client.post("/missions", json=single_target_mission_data)
        mission_id = mission_response.json()["id"]
        target_id = mission_response.json()["targets"][0]["id"]

        # Complete the mission
        await client.patch(f"/missions/{mission_id}/complete")

        # Try to update notes
        response = await client.patch(
            f"/targets/{target_id}",
            json={"notes": "New notes"}
        )

        assert response.status_code == 409
        assert "completed" in response.json()["detail"]


class TestMarkTargetComplete:
    """Tests for marking target as completed via PATCH /targets/{id}."""

    async def test_complete_target_success(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test successfully marking target as completed."""
        # Create mission
        mission_response = await client.post("/missions", json=valid_mission_data)
        target_id = mission_response.json()["targets"][0]["id"]

        # Complete target
        response = await client.patch(
            f"/targets/{target_id}",
            json={"is_completed": True}
        )

        assert response.status_code == 200
        assert response.json()["is_completed"] is True

    async def test_complete_target_on_completed_mission(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test completing target when mission already completed returns 409."""
        # Create mission
        mission_response = await client.post("/missions", json=valid_mission_data)
        mission_id = mission_response.json()["id"]
        target_id = mission_response.json()["targets"][0]["id"]

        # Complete mission first
        await client.patch(f"/missions/{mission_id}/complete")

        # Try to complete target
        response = await client.patch(
            f"/targets/{target_id}",
            json={"is_completed": True}
        )

        assert response.status_code == 409
        assert "mission is already completed" in response.json()["detail"]

    async def test_uncomplete_target_not_allowed(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test uncompleting a target returns 400."""
        # Create mission
        mission_response = await client.post("/missions", json=valid_mission_data)
        target_id = mission_response.json()["targets"][0]["id"]

        # Complete target
        await client.patch(f"/targets/{target_id}", json={"is_completed": True})

        # Try to uncomplete target
        response = await client.patch(
            f"/targets/{target_id}",
            json={"is_completed": False}
        )

        assert response.status_code == 400
        assert "uncomplete" in response.json()["detail"].lower()


class TestTargetMissionAutoCompletion:
    """Tests for automatic mission completion when all targets done."""

    async def test_mission_auto_completes_when_all_targets_done(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test mission is auto-completed when all targets are completed."""
        # Create mission with 2 targets
        mission_response = await client.post("/missions", json=valid_mission_data)
        mission_id = mission_response.json()["id"]
        targets = mission_response.json()["targets"]

        # Complete first target
        await client.patch(f"/targets/{targets[0]['id']}", json={"is_completed": True})

        # Check mission not yet completed
        mission = await client.get(f"/missions/{mission_id}")
        assert mission.json()["is_completed"] is False

        # Complete second target
        await client.patch(f"/targets/{targets[1]['id']}", json={"is_completed": True})

        # Check mission is now completed
        mission = await client.get(f"/missions/{mission_id}")
        assert mission.json()["is_completed"] is True

    async def test_single_target_mission_auto_completes(
        self, client: AsyncClient, single_target_mission_data: dict
    ):
        """Test single-target mission auto-completes when target is done."""
        # Create mission
        mission_response = await client.post("/missions", json=single_target_mission_data)
        mission_id = mission_response.json()["id"]
        target_id = mission_response.json()["targets"][0]["id"]

        # Complete target
        await client.patch(f"/targets/{target_id}", json={"is_completed": True})

        # Check mission is completed
        mission = await client.get(f"/missions/{mission_id}")
        assert mission.json()["is_completed"] is True


class TestUpdateTargetNotesAndComplete:
    """Tests for updating notes and completion in same request."""

    async def test_update_notes_and_complete_same_request(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test updating notes and completing target in same request."""
        # Create mission
        mission_response = await client.post("/missions", json=valid_mission_data)
        target_id = mission_response.json()["targets"][0]["id"]

        # Update notes and complete
        response = await client.patch(
            f"/targets/{target_id}",
            json={"notes": "Final report", "is_completed": True}
        )

        assert response.status_code == 200
        assert response.json()["notes"] == "Final report"
        assert response.json()["is_completed"] is True

    async def test_empty_update_no_change(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test empty update request doesn't change target."""
        # Create mission
        mission_response = await client.post("/missions", json=valid_mission_data)
        target = mission_response.json()["targets"][0]
        target_id = target["id"]

        # Empty update
        response = await client.patch(f"/targets/{target_id}", json={})

        assert response.status_code == 200
        assert response.json()["notes"] == target["notes"]
        assert response.json()["is_completed"] == target["is_completed"]

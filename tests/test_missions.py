"""Tests for Mission endpoints."""
import pytest
from httpx import AsyncClient


class TestCreateMission:
    """Tests for POST /missions endpoint."""

    async def test_create_mission_success(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test successful mission creation with targets."""
        response = await client.post("/missions", json=valid_mission_data)

        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert data["is_completed"] is False
        assert data["cat_id"] is None
        assert len(data["targets"]) == 2

    async def test_create_mission_single_target(
        self, client: AsyncClient, single_target_mission_data: dict
    ):
        """Test mission creation with minimum 1 target."""
        response = await client.post("/missions", json=single_target_mission_data)

        assert response.status_code == 201
        assert len(response.json()["targets"]) == 1

    async def test_create_mission_max_targets(
        self, client: AsyncClient, max_targets_mission_data: dict
    ):
        """Test mission creation with maximum 3 targets."""
        response = await client.post("/missions", json=max_targets_mission_data)

        assert response.status_code == 201
        assert len(response.json()["targets"]) == 3

    async def test_create_mission_no_targets(self, client: AsyncClient):
        """Test mission creation with no targets returns validation error."""
        response = await client.post("/missions", json={"targets": []})

        assert response.status_code == 422

    async def test_create_mission_too_many_targets(self, client: AsyncClient):
        """Test mission creation with more than 3 targets returns validation error."""
        data = {
            "targets": [
                {"name": f"Target {i}", "country": "Country", "notes": ""}
                for i in range(4)
            ]
        }
        response = await client.post("/missions", json=data)

        assert response.status_code == 422

    async def test_create_mission_duplicate_target_names(self, client: AsyncClient):
        """Test mission creation with duplicate target names returns error."""
        data = {
            "targets": [
                {"name": "Same Name", "country": "Germany", "notes": ""},
                {"name": "Same Name", "country": "France", "notes": ""},
            ]
        }
        response = await client.post("/missions", json=data)

        assert response.status_code == 422
        assert "unique" in response.json()["detail"][0]["msg"].lower()


class TestGetMissions:
    """Tests for GET /missions endpoints."""

    async def test_get_missions_empty(self, client: AsyncClient):
        """Test getting missions when none exist."""
        response = await client.get("/missions")

        assert response.status_code == 200
        assert response.json() == []

    async def test_get_missions_list(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test getting list of missions."""
        await client.post("/missions", json=valid_mission_data)
        await client.post("/missions", json=valid_mission_data)

        response = await client.get("/missions")

        assert response.status_code == 200
        assert len(response.json()) == 2

    async def test_get_mission_by_id(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test getting mission by ID."""
        create_response = await client.post("/missions", json=valid_mission_data)
        mission_id = create_response.json()["id"]

        response = await client.get(f"/missions/{mission_id}")

        assert response.status_code == 200
        assert response.json()["id"] == mission_id
        assert len(response.json()["targets"]) == 2

    async def test_get_mission_not_found(self, client: AsyncClient):
        """Test getting non-existent mission returns 404."""
        response = await client.get("/missions/99999")

        assert response.status_code == 404


class TestAssignMission:
    """Tests for PATCH /missions/{id}/assign endpoint."""

    async def test_assign_mission_success(
        self,
        client: AsyncClient,
        valid_cat_data: dict,
        valid_mission_data: dict,
        mock_breed_validation
    ):
        """Test successful mission assignment to cat."""
        # Create cat and mission
        cat_response = await client.post("/cats", json=valid_cat_data)
        cat_id = cat_response.json()["id"]

        mission_response = await client.post("/missions", json=valid_mission_data)
        mission_id = mission_response.json()["id"]

        # Assign mission
        response = await client.patch(
            f"/missions/{mission_id}/assign",
            json={"cat_id": cat_id}
        )

        assert response.status_code == 200
        assert response.json()["cat_id"] == cat_id

    async def test_assign_mission_not_found(
        self, client: AsyncClient, valid_cat_data: dict, mock_breed_validation
    ):
        """Test assigning non-existent mission returns 404."""
        cat_response = await client.post("/cats", json=valid_cat_data)
        cat_id = cat_response.json()["id"]

        response = await client.patch(
            "/missions/99999/assign",
            json={"cat_id": cat_id}
        )

        assert response.status_code == 404

    async def test_assign_mission_cat_not_found(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test assigning mission to non-existent cat returns 404."""
        mission_response = await client.post("/missions", json=valid_mission_data)
        mission_id = mission_response.json()["id"]

        response = await client.patch(
            f"/missions/{mission_id}/assign",
            json={"cat_id": 99999}
        )

        assert response.status_code == 404

    async def test_assign_completed_mission(
        self,
        client: AsyncClient,
        valid_cat_data: dict,
        single_target_mission_data: dict,
        mock_breed_validation
    ):
        """Test assigning completed mission returns 409."""
        # Create cat
        cat_response = await client.post("/cats", json=valid_cat_data)
        cat_id = cat_response.json()["id"]

        # Create mission
        mission_response = await client.post("/missions", json=single_target_mission_data)
        mission_id = mission_response.json()["id"]

        # Complete the mission manually
        await client.patch(f"/missions/{mission_id}/complete")

        # Try to assign
        response = await client.patch(
            f"/missions/{mission_id}/assign",
            json={"cat_id": cat_id}
        )

        assert response.status_code == 409
        assert "completed" in response.json()["detail"]


class TestDeleteMission:
    """Tests for DELETE /missions/{id} endpoint."""

    async def test_delete_mission_success(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test successful mission deletion."""
        create_response = await client.post("/missions", json=valid_mission_data)
        mission_id = create_response.json()["id"]

        response = await client.delete(f"/missions/{mission_id}")

        assert response.status_code == 204

        # Verify deletion
        get_response = await client.get(f"/missions/{mission_id}")
        assert get_response.status_code == 404

    async def test_delete_mission_not_found(self, client: AsyncClient):
        """Test deleting non-existent mission returns 404."""
        response = await client.delete("/missions/99999")

        assert response.status_code == 404

    async def test_delete_assigned_mission(
        self,
        client: AsyncClient,
        valid_cat_data: dict,
        valid_mission_data: dict,
        mock_breed_validation
    ):
        """Test deleting assigned mission returns 409."""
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
        assert "assigned" in response.json()["detail"]


class TestCompleteMission:
    """Tests for PATCH /missions/{id}/complete endpoint."""

    async def test_complete_mission_success(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test manually completing a mission."""
        create_response = await client.post("/missions", json=valid_mission_data)
        mission_id = create_response.json()["id"]

        response = await client.patch(f"/missions/{mission_id}/complete")

        assert response.status_code == 200
        assert response.json()["is_completed"] is True

    async def test_complete_already_completed_mission(
        self, client: AsyncClient, valid_mission_data: dict
    ):
        """Test completing already completed mission returns 409."""
        create_response = await client.post("/missions", json=valid_mission_data)
        mission_id = create_response.json()["id"]

        # Complete first time
        await client.patch(f"/missions/{mission_id}/complete")

        # Try to complete again
        response = await client.patch(f"/missions/{mission_id}/complete")

        assert response.status_code == 409
        assert "already completed" in response.json()["detail"]

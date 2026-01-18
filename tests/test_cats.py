"""Tests for Spy Cat endpoints."""
import pytest
from httpx import AsyncClient


class TestCreateCat:
    """Tests for POST /cats endpoint."""

    async def test_create_cat_success(
        self, client: AsyncClient, valid_cat_data: dict, mock_breed_validation
    ):
        """Test successful cat creation."""
        response = await client.post("/cats", json=valid_cat_data)

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == valid_cat_data["name"]
        assert data["years_of_experience"] == valid_cat_data["years_of_experience"]
        assert data["breed"] == valid_cat_data["breed"]
        assert data["salary"] == valid_cat_data["salary"]
        assert "id" in data

    async def test_create_cat_invalid_breed(
        self, client: AsyncClient, valid_cat_data: dict, mock_breed_validation_fail
    ):
        """Test cat creation with invalid breed returns 400."""
        valid_cat_data["breed"] = "FakeBreed"
        response = await client.post("/cats", json=valid_cat_data)

        assert response.status_code == 400
        assert "Invalid breed" in response.json()["detail"]

    async def test_create_cat_api_unavailable(
        self, client: AsyncClient, valid_cat_data: dict, mock_breed_api_unavailable
    ):
        """Test cat creation when TheCatAPI is unavailable returns 503."""
        response = await client.post("/cats", json=valid_cat_data)

        assert response.status_code == 503
        assert "timed out" in response.json()["detail"]

    async def test_create_cat_missing_name(
        self, client: AsyncClient, mock_breed_validation
    ):
        """Test cat creation without name returns validation error."""
        data = {
            "years_of_experience": 5,
            "breed": "Persian",
            "salary": "5000.00"
        }
        response = await client.post("/cats", json=data)

        assert response.status_code == 422

    async def test_create_cat_negative_experience(
        self, client: AsyncClient, mock_breed_validation
    ):
        """Test cat creation with negative experience returns validation error."""
        data = {
            "name": "Test Cat",
            "years_of_experience": -1,
            "breed": "Persian",
            "salary": "5000.00"
        }
        response = await client.post("/cats", json=data)

        assert response.status_code == 422

    async def test_create_cat_negative_salary(
        self, client: AsyncClient, mock_breed_validation
    ):
        """Test cat creation with negative salary returns validation error."""
        data = {
            "name": "Test Cat",
            "years_of_experience": 5,
            "breed": "Persian",
            "salary": "-100.00"
        }
        response = await client.post("/cats", json=data)

        assert response.status_code == 422


class TestGetCats:
    """Tests for GET /cats endpoints."""

    async def test_get_cats_empty(self, client: AsyncClient):
        """Test getting cats when none exist."""
        response = await client.get("/cats")

        assert response.status_code == 200
        assert response.json() == []

    async def test_get_cats_list(
        self, client: AsyncClient, valid_cat_data: dict, mock_breed_validation
    ):
        """Test getting list of cats."""
        # Create two cats
        await client.post("/cats", json=valid_cat_data)
        valid_cat_data["name"] = "Shadow"
        await client.post("/cats", json=valid_cat_data)

        response = await client.get("/cats")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

    async def test_get_cat_by_id(
        self, client: AsyncClient, valid_cat_data: dict, mock_breed_validation
    ):
        """Test getting a cat by ID."""
        create_response = await client.post("/cats", json=valid_cat_data)
        cat_id = create_response.json()["id"]

        response = await client.get(f"/cats/{cat_id}")

        assert response.status_code == 200
        assert response.json()["id"] == cat_id
        assert response.json()["name"] == valid_cat_data["name"]

    async def test_get_cat_not_found(self, client: AsyncClient):
        """Test getting non-existent cat returns 404."""
        response = await client.get("/cats/99999")

        assert response.status_code == 404
        assert "not found" in response.json()["detail"]


class TestUpdateCat:
    """Tests for PATCH /cats/{id} endpoint."""

    async def test_update_cat_salary(
        self, client: AsyncClient, valid_cat_data: dict, mock_breed_validation
    ):
        """Test updating cat salary."""
        create_response = await client.post("/cats", json=valid_cat_data)
        cat_id = create_response.json()["id"]

        update_data = {"salary": "7500.00"}
        response = await client.patch(f"/cats/{cat_id}", json=update_data)

        assert response.status_code == 200
        assert response.json()["salary"] == "7500.00"
        # Other fields unchanged
        assert response.json()["name"] == valid_cat_data["name"]

    async def test_update_cat_not_found(self, client: AsyncClient):
        """Test updating non-existent cat returns 404."""
        response = await client.patch("/cats/99999", json={"salary": "1000.00"})

        assert response.status_code == 404

    async def test_update_cat_negative_salary(
        self, client: AsyncClient, valid_cat_data: dict, mock_breed_validation
    ):
        """Test updating cat with negative salary returns validation error."""
        create_response = await client.post("/cats", json=valid_cat_data)
        cat_id = create_response.json()["id"]

        response = await client.patch(f"/cats/{cat_id}", json={"salary": "-100.00"})

        assert response.status_code == 422


class TestDeleteCat:
    """Tests for DELETE /cats/{id} endpoint."""

    async def test_delete_cat_success(
        self, client: AsyncClient, valid_cat_data: dict, mock_breed_validation
    ):
        """Test successful cat deletion."""
        create_response = await client.post("/cats", json=valid_cat_data)
        cat_id = create_response.json()["id"]

        response = await client.delete(f"/cats/{cat_id}")

        assert response.status_code == 204

        # Verify cat is deleted
        get_response = await client.get(f"/cats/{cat_id}")
        assert get_response.status_code == 404

    async def test_delete_cat_not_found(self, client: AsyncClient):
        """Test deleting non-existent cat returns 404."""
        response = await client.delete("/cats/99999")

        assert response.status_code == 404

    async def test_delete_cat_with_active_mission(
        self,
        client: AsyncClient,
        valid_cat_data: dict,
        valid_mission_data: dict,
        mock_breed_validation
    ):
        """Test deleting cat with active mission returns 409."""
        # Create cat
        cat_response = await client.post("/cats", json=valid_cat_data)
        cat_id = cat_response.json()["id"]

        # Create and assign mission
        mission_response = await client.post("/missions", json=valid_mission_data)
        mission_id = mission_response.json()["id"]
        await client.patch(f"/missions/{mission_id}/assign", json={"cat_id": cat_id})

        # Try to delete cat
        response = await client.delete(f"/cats/{cat_id}")

        assert response.status_code == 409
        assert "active mission" in response.json()["detail"]
import httpx

from app.exceptions import ExternalServiceException, ValidationException


class BreedValidationService:
    CAT_API_URL = "https://api.thecatapi.com/v1/breeds"
    TIMEOUT = 10.0

    async def validate_breed(self, breed: str) -> None:
        """
        Validates that the breed exists via TheCatAPI.
        Raises ValidationException if breed is invalid.
        Raises ExternalServiceException if API is unavailable.
        """
        try:
            async with httpx.AsyncClient(timeout=self.TIMEOUT) as client:
                response = await client.get(self.CAT_API_URL)
                response.raise_for_status()
                breeds = response.json()

                breed_names = [b.get("name", "").lower() for b in breeds]
                if breed.lower() not in breed_names:
                    raise ValidationException(
                        f"Invalid breed: {breed}. Breed not found in TheCatAPI."
                    )

        except httpx.TimeoutException:
            raise ExternalServiceException(
                "TheCatAPI request timed out. Please try again later."
            )
        except httpx.HTTPStatusError as e:
            raise ExternalServiceException(
                f"TheCatAPI returned error: {e.response.status_code}"
            )
        except httpx.RequestError as e:
            raise ExternalServiceException(
                f"Failed to connect to TheCatAPI: {str(e)}"
            )
        except ValidationException:
            raise
        except Exception as e:
            raise ExternalServiceException(
                f"Unexpected error validating breed: {str(e)}"
            )

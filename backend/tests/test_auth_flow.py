
from fastapi.testclient import TestClient

from backend.main import app


def run_authentication_tests():
    with TestClient(app) as client:

        print("\n========== AICUXORA AUTHENTICATION TESTS ==========")

        # 1. Health check
        response = client.get("/health")
        print("HEALTH CHECK:", response.status_code)

        # 2. Register user
        user_data = {
            "name": "AICUXORA Test User",
            "email": "testuser@aicuxora.com",
            "password": "TestPassword123!"
        }

        response = client.post("/auth/register", json=user_data)
        print("REGISTRATION:", response.status_code)

        if response.status_code not in (201, 409):
            print("REGISTRATION ERROR:", response.text)
            return

        # 3. Duplicate registration check
        duplicate = client.post("/auth/register", json=user_data)
        print("DUPLICATE REGISTRATION:", duplicate.status_code)

        # 4. Login
        login = client.post(
            "/auth/login",
            data={
                "username": user_data["email"],
                "password": user_data["password"]
            }
        )

        print("LOGIN:", login.status_code)

        if login.status_code != 200:
            print("LOGIN ERROR:", login.text)
            return

        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 5. Protected profile
        profile = client.get("/auth/me", headers=headers)
        print("PROTECTED PROFILE:", profile.status_code)

        # 6. Invalid token
        invalid = client.get(
            "/auth/me",
            headers={"Authorization": "Bearer invalid-token"}
        )
        print("INVALID TOKEN REJECTION:", invalid.status_code)

        # 7. Wrong password
        wrong_password = client.post(
            "/auth/login",
            data={
                "username": user_data["email"],
                "password": "WrongPassword123!"
            }
        )
        print("WRONG PASSWORD REJECTION:", wrong_password.status_code)

        if profile.status_code == 200:
            print("PROFILE:", profile.json())


if __name__ == "__main__":
    run_authentication_tests()

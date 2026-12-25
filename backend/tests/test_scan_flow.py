
from fastapi.testclient import TestClient

from backend.main import app
from backend.database.connection import SessionLocal
from backend.database import crud


client = TestClient(app)

print("\n========== AICUXORA SCAN API TESTS ==========")

# 1. Unauthenticated access must be rejected.
response = client.get("/scans/")
print("UNAUTHENTICATED ACCESS:", response.status_code)
assert response.status_code == 401

# 2. Log in using the test account created earlier.
login_response = client.post(
    "/auth/login",
    data={
        "username": "testuser@aicuxora.com",
        "password": "TestPassword123!",
    },
)

print("LOGIN:", login_response.status_code)
assert login_response.status_code == 200

token = login_response.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# 3. List scans.
list_response = client.get("/scans/", headers=headers)
print("LIST SCANS:", list_response.status_code)
assert list_response.status_code == 200
assert "scans" in list_response.json()

# 4. Create a temporary scan directly through CRUD.
db = SessionLocal()

try:
    user = crud.get_user_by_email(db, "testuser@aicuxora.com")
    assert user is not None

    scan = crud.create_scan(
        db=db,
        user_id=user.id,
        input_text="Temporary scan for API testing",
        context=None,
        decision="ALLOW",
        overall_risk_score=10,
    )

    scan_id = scan.id

finally:
    db.close()

# 5. Retrieve the scan through the API.
detail_response = client.get(
    f"/scans/{scan_id}",
    headers=headers,
)

print("GET SCAN:", detail_response.status_code)
assert detail_response.status_code == 200
assert detail_response.json()["id"] == scan_id

# 6. Delete the temporary scan.
delete_response = client.delete(
    f"/scans/{scan_id}",
    headers=headers,
)

print("DELETE SCAN:", delete_response.status_code)
assert delete_response.status_code == 200

# 7. Confirm the scan no longer exists.
missing_response = client.get(
    f"/scans/{scan_id}",
    headers=headers,
)

print("DELETED SCAN CHECK:", missing_response.status_code)
assert missing_response.status_code == 404

print("\nALL SCAN API TESTS PASSED!")

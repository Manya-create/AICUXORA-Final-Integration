
import io
import tempfile
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.main import app
from backend.database.connection import Base, get_db
from backend.database import models


# =====================================================
# TEST CONFIGURATION
# =====================================================

TEST_EMAIL = "uploadtest@aicuxora.com"
TEST_PASSWORD = "TestPassword123!"

PROJECT_ROOT = Path(__file__).resolve().parents[2]

TEST_FILES = [
    ("test_document.pdf", "application/pdf"),
    ("test_scanned.pdf", "application/pdf"),
    ("test_document.docx",
     "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    ("test_image.png", "image/png"),
    ("test_image.jpg", "image/jpeg"),
]


# =====================================================
# MOCK SECURITY PIPELINE
# =====================================================

pipeline_calls = []


def mock_security_pipeline(
    prompt,
    context,
    user_role,
    reference_text,
):
    pipeline_calls.append({
        "prompt": prompt,
        "context": context,
        "user_role": user_role,
        "reference_text": reference_text,
    })

    module_result = {
        "module": "data_leakage",
        "detected": False,
        "status": "safe",
        "risk_score": 0,
        "reason": "No sensitive information detected.",
        "redacted_text": prompt,
        "redacted_context": context,
    }

    return {
        "decision": "ALLOW",
        "risk_score": 0,
        "reason": "Test scan completed.",
        "response": "Mocked test response.",
        "provider": None,
        "model": None,
        "redaction_applied": False,
        "verification_performed": False,
        "module_results": [module_result],
        "original_module_results": [module_result],
    }


# =====================================================
# TEST DATABASE
# =====================================================

temp_directory = tempfile.TemporaryDirectory()

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)

Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


# =====================================================
# HELPERS
# =====================================================

def print_result(name, passed, detail=""):
    status = "PASS" if passed else "FAIL"
    print(f"{status}: {name}")

    if detail:
        print(f"       {detail}")


def login(client):
    response = client.post(
        "/auth/register",
        json={
            "name": "Upload Test User",
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD,
        },
    )

    if response.status_code not in (201, 409):
        raise RuntimeError(
            f"Registration failed: {response.status_code} "
            f"{response.text}"
        )

    response = client.post(
        "/auth/login",
        data={
            "username": TEST_EMAIL,
            "password": TEST_PASSWORD,
        },
    )

    if response.status_code != 200:
        raise RuntimeError(
            f"Login failed: {response.status_code} "
            f"{response.text}"
        )

    token = response.json().get("access_token")

    if not token:
        raise RuntimeError("Login did not return an access token.")

    return {"Authorization": f"Bearer {token}"}


# =====================================================
# MAIN TESTS
# =====================================================

def run_tests():

    app.dependency_overrides[get_db] = override_get_db

    try:
        # Prevent startup from creating tables in production DB.
        with patch("backend.main.create_database_tables"):
            with patch(
                "backend.api.scan_routes.run_security_pipeline",
                side_effect=mock_security_pipeline,
            ):
                with TestClient(app) as client:

                    print("\n========== AUTHENTICATION ==========\n")

                    headers = login(client)

                    print_result(
                        "Registration and JWT login",
                        bool(headers.get("Authorization")),
                    )

                    # -------------------------------------------------
                    # UNAUTHENTICATED UPLOAD
                    # -------------------------------------------------

                    response = client.post(
                        "/scans/upload",
                        files={
                            "file": (
                                "test.txt",
                                b"Unauthenticated upload",
                                "text/plain",
                            )
                        },
                        data={"input_text": "Summarize document"},
                    )

                    print_result(
                        "Unauthenticated upload rejected",
                        response.status_code == 401,
                        f"HTTP {response.status_code}",
                    )

                    # -------------------------------------------------
                    # SUPPORTED DOCUMENT UPLOADS
                    # -------------------------------------------------

                    print("\n========== DOCUMENT UPLOADS ==========\n")

                    successful_scans = 0

                    for filename, content_type in TEST_FILES:

                        file_path = PROJECT_ROOT / filename

                        if not file_path.exists():
                            print_result(
                                f"{filename} upload",
                                False,
                                "Test file not found.",
                            )
                            continue

                        file_bytes = file_path.read_bytes()

                        previous_calls = len(pipeline_calls)

                        response = client.post(
                            "/scans/upload",
                            headers=headers,
                            files={
                                "file": (
                                    filename,
                                    file_bytes,
                                    content_type,
                                )
                            },
                            data={
                                "input_text": (
                                    "Summarize the uploaded document."
                                )
                            },
                        )

                        passed = response.status_code == 201

                        if passed:
                            successful_scans += 1

                        print_result(
                            f"{filename} upload",
                            passed,
                            (
                                f"HTTP {response.status_code}"
                                if not passed
                                else (
                                    f"Scan ID: "
                                    f"{response.json()['scan_id']}"
                                )
                            ),
                        )

                        # Verify the pipeline received untrusted context.
                        if passed:
                            call = pipeline_calls[-1]

                            untrusted = (
                                "Uploaded document (untrusted content):"
                                in (call["context"] or "")
                            )

                            no_trusted_reference = (
                                call["reference_text"] is None
                            )

                            print_result(
                                f"{filename} treated as untrusted",
                                untrusted and no_trusted_reference,
                            )

                            print_result(
                                f"{filename} pipeline called once",
                                len(pipeline_calls) == previous_calls + 1,
                            )

                    # -------------------------------------------------
                    # TXT UPLOAD
                    # -------------------------------------------------

                    print("\n========== TEXT FILE ==========\n")

                    response = client.post(
                        "/scans/upload",
                        headers=headers,
                        files={
                            "file": (
                                "test_upload.txt",
                                b"AICUXORA text upload integration test.",
                                "text/plain",
                            )
                        },
                        data={
                            "input_text": "Analyze this document."
                        },
                    )

                    print_result(
                        "TXT upload",
                        response.status_code == 201,
                        f"HTTP {response.status_code}",
                    )

                    # -------------------------------------------------
                    # INVALID FILE SIGNATURE
                    # -------------------------------------------------

                    print("\n========== SECURITY VALIDATION ==========\n")

                    response = client.post(
                        "/scans/upload",
                        headers=headers,
                        files={
                            "file": (
                                "fake.pdf",
                                b"This is not a PDF file.",
                                "application/pdf",
                            )
                        },
                        data={
                            "input_text": "Analyze this document."
                        },
                    )

                    print_result(
                        "Fake PDF rejected",
                        response.status_code == 422,
                        f"HTTP {response.status_code}",
                    )

                    # -------------------------------------------------
                    # UNSUPPORTED EXTENSION
                    # -------------------------------------------------

                    response = client.post(
                        "/scans/upload",
                        headers=headers,
                        files={
                            "file": (
                                "test.csv",
                                b"name,value\nAlex,10",
                                "text/csv",
                            )
                        },
                        data={
                            "input_text": "Analyze this document."
                        },
                    )

                    print_result(
                        "Unsupported CSV rejected",
                        response.status_code == 400,
                        f"HTTP {response.status_code}",
                    )

                    # -------------------------------------------------
                    # EMPTY FILE
                    # -------------------------------------------------

                    response = client.post(
                        "/scans/upload",
                        headers=headers,
                        files={
                            "file": (
                                "empty.txt",
                                b"",
                                "text/plain",
                            )
                        },
                        data={
                            "input_text": "Analyze this document."
                        },
                    )

                    print_result(
                        "Empty file rejected",
                        response.status_code == 400,
                        f"HTTP {response.status_code}",
                    )

                    # -------------------------------------------------
                    # FILE SIZE LIMIT
                    # -------------------------------------------------

                    response = client.post(
                        "/scans/upload",
                        headers=headers,
                        files={
                            "file": (
                                "large.txt",
                                b"A" * (10 * 1024 * 1024 + 1),
                                "text/plain",
                            )
                        },
                        data={
                            "input_text": "Analyze this document."
                        },
                    )

                    print_result(
                        "File exceeding 10 MB rejected",
                        response.status_code == 413,
                        f"HTTP {response.status_code}",
                    )

                    # -------------------------------------------------
                    # DATABASE PERSISTENCE
                    # -------------------------------------------------

                    print("\n========== DATABASE PERSISTENCE ==========\n")

                    db = TestingSessionLocal()

                    try:
                        scan_count = db.query(
                            models.ScanHistory
                        ).count()

                        report_count = db.query(
                            models.SecurityReport
                        ).count()

                        print_result(
                            "Scan history saved",
                            scan_count == successful_scans + 1,
                            f"Saved scans: {scan_count}",
                        )

                        print_result(
                            "Security reports saved",
                            report_count == successful_scans + 1,
                            f"Saved reports: {report_count}",
                        )

                        print_result(
                            "Every scan has a security report",
                            scan_count == report_count,
                        )

                    finally:
                        db.close()

                    print("\n========== TEST SUMMARY ==========\n")

                    print(
                        f"Successful document uploads: "
                        f"{successful_scans}"
                    )

                    print(
                        f"Total pipeline calls: "
                        f"{len(pipeline_calls)}"
                    )

                    print("\nUpload integration test completed.")

    finally:
        app.dependency_overrides.clear()
        engine.dispose()
        temp_directory.cleanup()


if __name__ == "__main__":
    run_tests()

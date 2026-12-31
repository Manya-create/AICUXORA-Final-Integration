
import os
import tempfile
import traceback

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
    UploadFile,
    File,
    Form,
)
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.core.dependencies import get_current_user
from backend.database.connection import get_db
from backend.database import crud
from backend.database.models import User, ScanHistory
from backend.schemas.scan_schema import (
    ScanCreate,
    ScanResponse,
    ScanListResponse,
    ScanExecutionResponse,
)
from backend.orchestrator.pipeline import run_security_pipeline
from backend.services.document_extractor import DocumentExtractor


router = APIRouter(prefix="/scans", tags=["Scan History"])


# ==========================================
# EXECUTE SECURITY SCAN
# ==========================================

@router.post(
    "/",
    response_model=ScanExecutionResponse,
    status_code=status.HTTP_201_CREATED,
)
def execute_scan(
    scan_data: ScanCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Run the security pipeline and save the scan and report."""

    try:
        # 1. Execute the complete security pipeline.
        result = run_security_pipeline(
            prompt=scan_data.input_text,
            context=scan_data.context,
            user_role=current_user.role,
            reference_text=scan_data.reference_text,
        )

        # 2. Get Module 3's redacted input and context.
        data_result = next(
            (
                item
                for item in result["module_results"]
                if item["module"] == "data_leakage"
            ),
            {},
        )

        safe_input = (
            data_result.get("redacted_text")
            or "[Input unavailable]"
        )

        safe_context = data_result.get("redacted_context")

        # 3. Retrieve original results before redaction.
        original_module_results = result.get(
            "original_module_results",
            result["module_results"],
        )

        # 4. Sanitize original module results for audit storage.
        safe_original_module_results = [
            {
                "module": item.get("module"),
                "detected": item.get("detected"),
                "status": item.get("status"),
                "risk_score": item.get("risk_score"),
                "reason": item.get("reason"),
            }
            for item in original_module_results
        ]

        # 5. Sanitize latest results after redaction and rechecking.
        safe_module_results = [
            {
                "module": item.get("module"),
                "detected": item.get("detected"),
                "status": item.get("status"),
                "risk_score": item.get("risk_score"),
                "reason": item.get("reason"),
            }
            for item in result["module_results"]
        ]

        # 6. Save sanitized scan history.
        scan = crud.create_scan(
            db=db,
            user_id=current_user.id,
            input_text=safe_input,
            context=safe_context,
            decision=result["decision"],
            overall_risk_score=result["risk_score"],
        )

        # 7. Save the associated security report.
        report = crud.create_security_report(
            db=db,
            scan_id=scan.id,
            risk_score=result["risk_score"],
            decision=result["decision"],
            reason=result["reason"],
            module_results=safe_original_module_results,
            details={
                "provider": result.get("provider"),
                "model": result.get("model"),
                "redaction_applied": result["redaction_applied"],
                "verification_performed": result["verification_performed"],
                "latest_module_results": safe_module_results,
            },
            redacted_text=safe_input,
        )

        # 8. Return scan execution response.
        return {
            "scan_id": scan.id,
            "report_id": report.id,
            "decision": result["decision"],
            "risk_score": result["risk_score"],
            "reason": result["reason"],
            "response": result.get("response"),
            "provider": result.get("provider"),
            "model": result.get("model"),
            "redaction_applied": result["redaction_applied"],
            "verification_performed": result["verification_performed"],
            "module_results": result["module_results"],
        }

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Security scan could not be completed.",
        )


# ==========================================
# DOCUMENT UPLOAD ENDPOINT
# ==========================================

MAX_DOCUMENT_SIZE = 10 * 1024 * 1024
MAX_EXTRACTED_TEXT = 100000

SUPPORTED_DOCUMENT_EXTENSIONS = {
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".docx",
    ".txt",
}


@router.post(
    "/upload",
    response_model=ScanExecutionResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_scan(
    file: UploadFile = File(...),
    input_text: str = Form(...),
    context: str | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Extract uploaded document text and run the security pipeline."""

    temp_path = None

    try:
        # 1. Validate filename and extension.
        if not file.filename:
            raise HTTPException(
                status_code=400,
                detail="Uploaded filename is missing.",
            )

        extension = os.path.splitext(file.filename)[1].lower()

        if extension not in SUPPORTED_DOCUMENT_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Unsupported format. Use PDF, PNG, JPG, JPEG, DOCX or TXT."
                ),
            )

        # 2. Validate instruction.
        if not input_text.strip() or len(input_text) > 50000:
            raise HTTPException(
                status_code=422,
                detail="Instruction must contain between 1 and 50000 characters.",
            )

        # 3. Read with a strict file-size limit.
        file_bytes = file.file.read(MAX_DOCUMENT_SIZE + 1)

        if not file_bytes:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty.",
            )

        if len(file_bytes) > MAX_DOCUMENT_SIZE:
            raise HTTPException(
                status_code=413,
                detail="File exceeds the 10 MB limit.",
            )

        # 4. Save temporarily for secure validation and extraction.
        with tempfile.NamedTemporaryFile(
            suffix=extension,
            delete=False,
        ) as temp_file:
            temp_file.write(file_bytes)
            temp_path = temp_file.name

        # 5. Extract text using the shared extractor.
        try:
            document_text = DocumentExtractor().extract_text(temp_path)

        except FileNotFoundError:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file could not be accessed.",
            )

        except ValueError as exc:
            raise HTTPException(
                status_code=422,
                detail=str(exc),
            )

        except RuntimeError as exc:
            raise HTTPException(
                status_code=422,
                detail=str(exc),
            )

        except Exception:
            traceback.print_exc()
            raise HTTPException(
                status_code=422,
                detail="Could not process the uploaded document.",
            )

        # 6. Enforce extracted text limit.
        if len(document_text) > MAX_EXTRACTED_TEXT:
            raise HTTPException(
                status_code=413,
                detail=(
                    "Extracted document text exceeds the 100000-character limit."
                ),
            )

        # 7. Treat uploaded content as UNTRUSTED context.
        document_context = (
            "Uploaded document (untrusted content):\n"
            + document_text
        )

        if context and context.strip():
            document_context += (
                "\n\nAdditional context:\n"
                + context.strip()
            )

        if len(document_context) > MAX_EXTRACTED_TEXT:
            raise HTTPException(
                status_code=413,
                detail=(
                    "Combined document text and context exceed "
                    "the 100000-character limit."
                ),
            )

        # 8. Build scan request.
        scan_data = ScanCreate(
            input_text=input_text,
            context=document_context,
            reference_text=None,
        )

        # 9. Execute the existing pipeline and save scan history.
        return execute_scan(scan_data, current_user, db)

    except HTTPException:
        raise

    except Exception:
        traceback.print_exc()
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Document security scan could not be completed.",
        )

    finally:
        # 10. Always clean up temporary files.
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

# ==========================================
# GET ALL SCANS FOR CURRENT USER
# ==========================================

@router.get("/", response_model=ScanListResponse)
def get_scans(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List authenticated user's scan history."""

    scans = db.scalars(
        select(ScanHistory)
        .where(ScanHistory.user_id == current_user.id)
        .order_by(ScanHistory.created_at.desc())
        .offset(skip)
        .limit(limit)
    ).all()

    total = db.scalar(
        select(func.count())
        .select_from(ScanHistory)
        .where(ScanHistory.user_id == current_user.id)
    ) or 0

    return {
        "total": total,
        "scans": scans,
    }


# ==========================================
# GET ONE SCAN
# ==========================================

@router.get("/{scan_id}", response_model=ScanResponse)
def get_scan(
    scan_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    scan = crud.get_scan_by_id(
        db=db,
        scan_id=scan_id,
        user_id=current_user.id,
    )

    if scan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found.",
        )

    return scan


# ==========================================
# DELETE ONE SCAN
# ==========================================

@router.delete("/{scan_id}")
def delete_scan(
    scan_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    deleted = crud.delete_scan(
        db=db,
        scan_id=scan_id,
        user_id=current_user.id,
    )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found.",
        )

    return {
        "message": "Scan deleted successfully.",
        "scan_id": scan_id,
    }

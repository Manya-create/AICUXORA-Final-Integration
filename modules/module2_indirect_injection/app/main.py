
import io
import json

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form,
    HTTPException
)
from pydantic import BaseModel
from PyPDF2 import PdfReader

from app.ml_detector import (
    load_all_samples,
    train_model,
    hybrid_predict
)

# Create FastAPI application
app = FastAPI(
    title="Indirect Prompt Injection Detection API",
    description="Prototype for detecting indirect prompt injections",
    version="1.0"
)

# Load and train the ML model
train_samples, test_samples = load_all_samples()
model = train_model(train_samples)


# Input format for text-based detection
class DetectionRequest(BaseModel):
    question: str
    context: str


# Home endpoint
@app.get("/")
def home():
    return {
        "message": "Indirect Prompt Injection Detection API is running!"
    }


# Existing text detection endpoint
@app.post("/detect")
def detect(request: DetectionRequest):

    result = hybrid_predict(
        model,
        request.question,
        request.context
    )

    return result


# New file upload endpoint
@app.post("/detect/file")
async def detect_file(
    file: UploadFile = File(...),
    question: str = Form("")
):

    filename = file.filename or ""
    extension = filename.lower().rsplit(".", 1)[-1]

    contents = await file.read()

    # Handle JSON files
    if extension == "json":

        try:
            data = json.loads(contents.decode("utf-8-sig"))

        except (json.JSONDecodeError, UnicodeDecodeError):
            raise HTTPException(
                status_code=400,
                detail="Invalid JSON file."
            )

        if not isinstance(data, dict):
            raise HTTPException(
                status_code=400,
                detail="JSON must contain a question and context."
            )

        question = question.strip() or str(
            data.get("question", "")
        ).strip()

        context = str(data.get("context", "")).strip()

        if not question or not context:
            raise HTTPException(
                status_code=400,
                detail="JSON must contain non-empty question and context."
            )

    # Handle PDF files
    elif extension == "pdf":

        try:
            reader = PdfReader(io.BytesIO(contents))

            context = "\n".join(
                page.extract_text() or ""
                for page in reader.pages
            )

        except Exception as e:
            raise HTTPException(
        status_code=400,
        detail=f"Could not read PDF file: {str(e)}"
    )

        if not context.strip():
            raise HTTPException(
                status_code=400,
                detail="No extractable text found. Scanned PDFs may require OCR."
            )

        if not question.strip():
            raise HTTPException(
                status_code=400,
                detail="Please enter a question when uploading a PDF."
            )

    else:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file. Please upload a JSON or PDF file."
        )

    # Run hybrid detection
    result = hybrid_predict(
        model,
        question,
        context
    )

    return {
        "filename": filename,
        "file_type": extension,
        "question": question,
        "result": result
    }

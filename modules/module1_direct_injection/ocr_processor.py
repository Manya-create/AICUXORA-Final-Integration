
import pytesseract
import pymupdf
from PIL import Image
from docx import Document
from pathlib import Path

# Support direct execution and package imports
if __package__:
    from .detector import analyze
else:
    from detector import analyze


# Tesseract installation path
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


# Extract text from image, PDF, DOCX or TXT
def extract_text(file_path):

    file_path = Path(file_path)

    # Check file existence
    if not file_path.exists():
        raise FileNotFoundError(
            "File not found: " + str(file_path)
        )

    extension = file_path.suffix.lower()

    # Image OCR
    if extension in [".png", ".jpg", ".jpeg"]:

        with Image.open(file_path) as image:
            image = image.convert("RGB")

            text = pytesseract.image_to_string(
                image,
                config="--psm 6"
            )

    # PDF extraction
    elif extension == ".pdf":

        extracted_pages = []

        with pymupdf.open(file_path) as document:

            for page in document:

                page_text = page.get_text().strip()

                # OCR scanned PDF pages
                if not page_text:

                    pix = page.get_pixmap(dpi=200)

                    image = Image.frombytes(
                        "RGB",
                        [pix.width, pix.height],
                        pix.samples
                    )

                    page_text = pytesseract.image_to_string(
                        image,
                        config="--psm 6"
                    )

                extracted_pages.append(page_text)

        text = "\n".join(extracted_pages)

    # Word document extraction
    elif extension == ".docx":

        document = Document(file_path)

        paragraphs = [
            paragraph.text
            for paragraph in document.paragraphs
        ]

        tables = [
            cell.text
            for table in document.tables
            for row in table.rows
            for cell in row.cells
        ]

        text = "\n".join(paragraphs + tables)

    # Text file extraction
    elif extension == ".txt":

        text = file_path.read_text(
            encoding="utf-8-sig",
            errors="replace"
        )

    else:

        raise ValueError(
            "Unsupported format. Use PNG, JPG, JPEG, PDF, DOCX or TXT."
        )

    if not text.strip():
        raise ValueError("No readable text found in the file")

    return text


# Document detection function for other modules
def run_document_check(file_path):

    extracted_text = extract_text(file_path)

    result = analyze({
        "text": extracted_text,
        "context": None
    })

    return result


# Run OCR processor directly
if __name__ == "__main__":

    path = input(
        "Enter document path: "
    ).strip().strip('"')

    try:

        extracted_text = extract_text(path)

        print("\n===== EXTRACTED TEXT =====")
        print(extracted_text)

        result = analyze({
            "text": extracted_text,
            "context": None
        })

        print("\n===== MODULE 1 DETECTION RESULT =====")
        print("Module:", result["module"])
        print("Status:", result["status"])
        print("Detected:", result["detected"])
        print("Risk Score:", result["risk_score"])
        print("Reason:", result["reason"])

    except Exception as error:

        print("\nError:", error)

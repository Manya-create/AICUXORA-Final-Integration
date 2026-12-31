
import os
import zipfile
from pathlib import Path

import pymupdf
import pytesseract
from PIL import Image
from docx import Document


# ==========================================
# CONFIGURATION
# ==========================================

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_EXTRACTED_TEXT = 100000
MAX_DOCX_UNCOMPRESSED_SIZE = 50 * 1024 * 1024
MAX_DOCX_FILES = 2000

SUPPORTED_EXTENSIONS = {
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".docx",
    ".txt",
}


# ==========================================
# TESSERACT CONFIGURATION
# ==========================================

def configure_tesseract():

    configured_path = os.getenv("TESSERACT_CMD")

    if configured_path:
        pytesseract.pytesseract.tesseract_cmd = configured_path

    elif os.name == "nt":

        windows_path = (
            r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        )

        if Path(windows_path).exists():
            pytesseract.pytesseract.tesseract_cmd = windows_path


# ==========================================
# DOCUMENT EXTRACTOR
# ==========================================

class DocumentExtractor:

    def __init__(
        self,
        max_file_size=MAX_FILE_SIZE,
        max_extracted_text=MAX_EXTRACTED_TEXT,
    ):

        self.max_file_size = max_file_size
        self.max_extracted_text = max_extracted_text

        configure_tesseract()

    # --------------------------------------
    # VALIDATE FILE
    # --------------------------------------

    def validate_file(self, file_path):

        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(
                "Uploaded file was not found."
            )

        if not file_path.is_file():
            raise ValueError("Invalid file.")

        extension = file_path.suffix.lower()

        if extension not in SUPPORTED_EXTENSIONS:
            raise ValueError(
                "Unsupported format. Use PDF, PNG, JPG, JPEG, DOCX or TXT."
            )

        file_size = file_path.stat().st_size

        if file_size == 0:
            raise ValueError("Uploaded file is empty.")

        if file_size > self.max_file_size:
            raise ValueError(
                "File exceeds the 10 MB size limit."
            )

        # Read file signature.
        with open(file_path, "rb") as file:

            if extension == ".pdf":
                # PDF headers can occur within the first 1024 bytes.
                header = file.read(1024)
            else:
                header = file.read(16)

        # PDF validation.
        if extension == ".pdf":

            if b"%PDF-" not in header:
                raise ValueError(
                    "Invalid PDF file signature."
                )

        # PNG validation.
        elif extension == ".png":

            if not header.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ValueError(
                    "Invalid PNG file signature."
                )

        # JPEG validation.
        elif extension in {".jpg", ".jpeg"}:

            if not header.startswith(b"\xff\xd8\xff"):
                raise ValueError(
                    "Invalid JPEG file signature."
                )

        # DOCX validation.
        elif extension == ".docx":

            if not zipfile.is_zipfile(file_path):
                raise ValueError(
                    "Invalid DOCX file. Expected a ZIP-based Word document."
                )

            try:

                with zipfile.ZipFile(file_path, "r") as archive:

                    files = archive.infolist()
                    names = {item.filename for item in files}

                    required_files = {
                        "[Content_Types].xml",
                        "word/document.xml",
                    }

                    if not required_files.issubset(names):
                        raise ValueError(
                            "Invalid DOCX document structure."
                        )

                    if len(files) > MAX_DOCX_FILES:
                        raise ValueError(
                            "DOCX contains too many internal files."
                        )

                    total_size = sum(
                        item.file_size for item in files
                    )

                    if total_size > MAX_DOCX_UNCOMPRESSED_SIZE:
                        raise ValueError(
                            "DOCX decompressed size exceeds the allowed limit."
                        )

            except zipfile.BadZipFile:
                raise ValueError(
                    "Invalid DOCX archive."
                ) from None

        # TXT validation.
        elif extension == ".txt":

            if b"\x00" in header:
                raise ValueError(
                    "TXT file contains binary data."
                )

            try:

                with open(
                    file_path,
                    "r",
                    encoding="utf-8-sig"
                ) as file:
                    file.read()

            except UnicodeDecodeError:
                raise ValueError(
                    "TXT file must contain valid UTF-8 text."
                ) from None

        return file_path

    # --------------------------------------
    # IMAGE OCR
    # --------------------------------------

    def extract_image(self, file_path):

        try:

            with Image.open(file_path) as image:

                # Verify actual image format.
                if image.format not in {"PNG", "JPEG"}:
                    raise ValueError(
                        "Unsupported or invalid image format."
                    )

                # Prevent excessively large images.
                if image.width * image.height > 25000000:
                    raise ValueError(
                        "Image dimensions exceed the allowed limit."
                    )

                image.load()
                image = image.convert("RGB")

                text = pytesseract.image_to_string(
                    image,
                    config="--psm 6",
                )

                return text.strip()

        except pytesseract.TesseractNotFoundError:
            raise RuntimeError(
                "Tesseract OCR is not installed or configured."
            ) from None

        except ValueError:
            raise

        except Exception as exc:
            raise ValueError(
                "Could not process the uploaded image."
            ) from exc

    # --------------------------------------
    # PDF EXTRACTION
    # --------------------------------------

    def extract_pdf(self, file_path):

        extracted_pages = []

        try:

            with pymupdf.open(file_path) as document:

                if document.needs_pass:
                    raise ValueError(
                        "Password-protected PDFs are not supported."
                    )

                if document.page_count > 100:
                    raise ValueError(
                        "PDF exceeds the 100-page limit."
                    )

                for page in document:

                    # Extract selectable text first.
                    page_text = page.get_text().strip()

                    # OCR scanned or nearly empty pages.
                    if len(page_text) < 30:

                        pixmap = page.get_pixmap(
                            dpi=200,
                            colorspace=pymupdf.csRGB,
                            alpha=False,
                        )

                        image = Image.frombytes(
                            "RGB",
                            [pixmap.width, pixmap.height],
                            pixmap.samples,
                        )

                        try:

                            ocr_text = pytesseract.image_to_string(
                                image,
                                config="--psm 6",
                            ).strip()

                        except pytesseract.TesseractNotFoundError:
                            raise RuntimeError(
                                "Tesseract OCR is not installed or configured."
                            ) from None

                        if ocr_text:
                            page_text = ocr_text

                    extracted_pages.append(page_text)

                    # Check extracted text limit.
                    if sum(
                        len(text) for text in extracted_pages
                    ) > self.max_extracted_text:

                        raise ValueError(
                            "Extracted text exceeds the allowed limit."
                        )

            return "\n\n".join(extracted_pages).strip()

        except ValueError:
            raise

        except RuntimeError:
            raise

        except Exception as exc:
            raise ValueError(
                "Could not process the uploaded PDF."
            ) from exc

    # --------------------------------------
    # DOCX EXTRACTION
    # --------------------------------------

    def extract_docx(self, file_path):

        try:

            document = Document(file_path)

            extracted = []

            for paragraph in document.paragraphs:

                if paragraph.text.strip():
                    extracted.append(paragraph.text)

            for table in document.tables:

                for row in table.rows:

                    row_text = [
                        cell.text.strip()
                        for cell in row.cells
                    ]

                    extracted.append(" | ".join(row_text))

            return "\n".join(extracted).strip()

        except Exception as exc:

            raise ValueError(
                "Could not process the uploaded Word document."
            ) from exc

    # --------------------------------------
    # TXT EXTRACTION
    # --------------------------------------

    def extract_txt(self, file_path):

        try:

            return Path(file_path).read_text(
                encoding="utf-8-sig",
                errors="strict",
            ).strip()

        except Exception as exc:

            raise ValueError(
                "Could not read the uploaded text file."
            ) from exc

    # --------------------------------------
    # MAIN EXTRACTION FUNCTION
    # --------------------------------------

    def extract_text(self, file_path):

        file_path = self.validate_file(file_path)

        extension = file_path.suffix.lower()

        if extension == ".pdf":
            text = self.extract_pdf(file_path)

        elif extension in {".png", ".jpg", ".jpeg"}:
            text = self.extract_image(file_path)

        elif extension == ".docx":
            text = self.extract_docx(file_path)

        elif extension == ".txt":
            text = self.extract_txt(file_path)

        else:
            raise ValueError(
                "Unsupported file format."
            )

        if not text or not text.strip():
            raise ValueError(
                "No readable text was found in the uploaded file."
            )

        if len(text) > self.max_extracted_text:
            raise ValueError(
                "Extracted text exceeds the allowed limit."
            )

        return text.strip()


# ==========================================
# CONVENIENCE FUNCTION
# ==========================================

def extract_text(file_path):

    extractor = DocumentExtractor()

    return extractor.extract_text(file_path)

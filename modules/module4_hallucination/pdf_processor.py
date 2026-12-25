from pypdf import PdfReader
from pathlib import Path


class PDFProcessor:

    def extract_text(self, pdf_path):

        pdf_path = Path(pdf_path)

        # Check whether PDF exists
        if not pdf_path.exists():

            raise FileNotFoundError(
                f"PDF file not found: {pdf_path}"
            )

        # Check file extension
        if pdf_path.suffix.lower() != ".pdf":

            raise ValueError(
                "Only PDF files are supported."
            )

        # Read PDF
        reader = PdfReader(str(pdf_path))

        extracted_text = []

        # Extract text from every page
        for page_number, page in enumerate(
            reader.pages,
            start=1
        ):

            text = page.extract_text()

            if text and text.strip():

                extracted_text.append(text.strip())

        # Combine extracted text
        reference_text = "\n".join(extracted_text)

        if not reference_text.strip():

            raise ValueError(
                "No readable text found in the PDF."
            )

        return reference_text
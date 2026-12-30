
import streamlit as st

from components.result_cards import analysis_summary
from services.analysis_service import upload_file_and_save


SUPPORTED_TYPES = [
    "pdf",
    "png",
    "jpg",
    "jpeg",
    "docx",
    "txt",
]

st.title("File Analysis")

st.caption(
    "Upload a document for security analysis. "
    "Supported formats: PDF, PNG, JPG, JPEG, DOCX and TXT."
)

file = st.file_uploader(
    "Upload a file",
    type=SUPPORTED_TYPES,
)

if file:

    st.table({
        "Filename": [file.name],
        "Type": [file.name.rsplit(".", 1)[-1].upper()],
        "Size": [f"{file.size / 1024:.1f} KB"],
    })

    if st.button("Analyze file", type="primary"):

        try:
            with st.status("Processing document...") as status:

                st.write("Uploading document to secure backend...")

                record = upload_file_and_save(
                    file.name,
                    file.getvalue(),
                )

                status.update(
                    label="Document analysis complete",
                    state="complete",
                )

            analysis_summary(record)

        except Exception as error:
            st.error(str(error))

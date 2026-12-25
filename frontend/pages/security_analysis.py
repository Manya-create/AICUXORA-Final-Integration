import streamlit as st
import config

from components.result_cards import analysis_summary
from services.analysis_service import run_and_save, upload_pdf_and_save
from services.file_reader import TYPES, extract_text


st.title("Security Analysis")
st.markdown("Analyze prompts and documents to identify potential AI security threats.")
st.divider()

text_tab, file_tab = st.tabs(["Text Input", "Upload File"])

with text_tab:
    st.subheader("Analyze Text or Prompt")

    prompt = st.text_area(
        "Enter your prompt or content",
        height=220,
        max_chars=config.MAX_CHARS,
        placeholder="Paste your prompt or content here..."
    )

    with st.expander("Additional Analysis Options (Optional)"):
        context = st.text_area(
            "Untrusted Context / Document Content",
            max_chars=config.MAX_CHARS,
            placeholder="Enter content from documents or other untrusted sources..."
        )
        reference_text = st.text_area(
            "Trusted Reference Information",
            max_chars=config.MAX_CHARS,
            placeholder="Enter trusted information for hallucination verification..."
        )

    if st.button("Analyze Text", type="primary", use_container_width=True):
        if not prompt.strip():
            st.warning("Please enter some text before analysis.")
        else:
            try:
                with st.spinner("Analyzing your content..."):
                    record = run_and_save(
                        prompt,
                        "prompt",
                        context=context,
                        reference_text=reference_text
                    )
                st.success("Text analysis completed!")
                analysis_summary(record)
            except Exception as error:
                st.error(f"Analysis failed: {error}")


with file_tab:
    st.subheader("Analyze a Document")
    st.markdown("Upload a document to check its contents for potential security threats.")

    uploaded_file = st.file_uploader(
        "Choose a file",
        type=TYPES,
        help="Supported formats: PDF, JSON, DOCX, TXT and CSV. Maximum size: 5 MB.",
        key="security_file_uploader"
    )

    if uploaded_file is not None:
        file_size_mb = uploaded_file.size / (1024 * 1024)

        st.success("File uploaded successfully!")

        col1, col2, col3 = st.columns(3)
        col1.metric("Filename", uploaded_file.name)
        col2.metric("File Type", uploaded_file.name.rsplit(".", 1)[-1].upper())
        col3.metric("File Size", f"{file_size_mb:.2f} MB")

        if st.button("Analyze File", type="primary", use_container_width=True):
            try:
                with st.status("Processing your document...") as status:
                    file_bytes = uploaded_file.getvalue()
                    extension = uploaded_file.name.rsplit(".", 1)[-1].lower()

                    if extension == "pdf":
                        record = upload_pdf_and_save(
                            uploaded_file.name,
                            file_bytes
                        )
                    else:
                        extracted_text = extract_text(
                            uploaded_file.name,
                            file_bytes
                        )
                        record = run_and_save(
                            extracted_text,
                            "file"
                        )

                    status.update(label="Analysis completed!", state="complete")

                st.success("File analysis completed!")
                analysis_summary(record)

            except ValueError as error:
                st.error(str(error))
            except Exception as error:
                st.error(f"File analysis failed: {error}")

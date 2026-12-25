import streamlit as st
from components.result_cards import analysis_summary
from services.analysis_service import run_and_save
from services.file_reader import TYPES, extract_text

st.title("File Analysis")
file = st.file_uploader("Upload a file", type=TYPES)
if file:
    st.table({"Filename": [file.name], "Type": [file.name.rsplit(".", 1)[-1].upper()],
              "Size": [f"{file.size / 1024:.1f} KB"]})
    if st.button("Analyze file", type="primary"):
        try:
            with st.status("Processing file...") as status:
                text = extract_text(file.name, file.getvalue())
                st.write("Text extracted. Running modules.")
                record = run_and_save(text, "file")
                status.update(label="Processing complete", state="complete")
            analysis_summary(record)
        except ValueError as e:
            st.error(str(e))

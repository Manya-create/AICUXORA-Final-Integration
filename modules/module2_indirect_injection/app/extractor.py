
def extract_txt(file_path):
    """
    Read text from a TXT file and return its contents.
    """

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            extracted_text = file.read()

        return extracted_text

    except FileNotFoundError:
        print("Error: File not found.")
        return ""

    except Exception as error:
        print("Error while reading file:", error)
        return ""

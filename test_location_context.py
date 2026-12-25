from modules.module3_data_leakage.detector import analyze_text

tests = [
    "Boston is a convenient meeting location.",
    "I can meet you in Cambridge or Boston.",
    "The office is located in New York.",
    "The meeting covers the North Shore territory.",
    "Michael is an Oncology Sales Specialist for the South Shore-Cape territory.",
    "The Northeast territory team will attend.",
    "Dana-Farber Cancer Institute, Longwood main campus.",
    "Brookline Pavilion, Level 6, Infusion Suite.",
    "Pfizer district office in Cambridge.",
    "Beth joined the Oncology leadership team from Seagen.",
    "Blueprint is going through portfolio alignment.",
    "Colleen Marsh-Beaulieu, RN, BSN attended.",
    "US Oncology Legal reviewed the agreement.",
    "Blue Cross Blue Shield of Massachusetts updated its policy."
]

for text in tests:
    print("\nINPUT:", text)
    results = analyze_text(text)
    print([(r.entity_type, text[r.start:r.end], round(r.score, 2)) for r in results])

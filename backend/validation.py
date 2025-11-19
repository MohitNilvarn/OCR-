import re

def clean_ocr_text(ocr_text: str) -> str:
    """
    Cleans OCR text by:
    - Removing non-ASCII characters (to drop Hindi/other languages)
    - Converting to lowercase
    - Removing extra spaces and newlines
    """
    # Keep only ASCII (English) text
    ascii_text = ocr_text.encode("ascii", errors="ignore").decode()
    # Normalize spaces and case
    cleaned_text = re.sub(r'\s+', ' ', ascii_text).strip().lower()
    return cleaned_text


def validate_ocr(form_data: dict, ocr_text: str) -> bool:
    print("OCR Extracted Text:", ocr_text)
    """
    Validates if the OCR text contains the relevant form data fields (name and dob).
    Ignores extra languages and unrelated text.
    """

    print("OCR Extracted Text:", ocr_text)
    cleaned_ocr = clean_ocr_text(ocr_text)
    print("Cleaned OCR Text:", cleaned_ocr)

    checks = []

    # ✅ Match full name
    if form_data.get("full_name", "").strip().lower() in cleaned_ocr:
        checks.append(True)
    else:
        checks.append(False)

    # ✅ Match DOB (assuming format YYYY-MM-DD or DD/MM/YYYY in form)
    dob = form_data.get("dob", "").strip()
    if dob:
        # Convert common date formats to a comparable string
        dob_patterns = [dob, dob.replace("-", " "), dob.replace("/", " ")]
        dob_match = any(d.lower() in cleaned_ocr for d in dob_patterns)
        checks.append(dob_match)
    else:
        checks.append(False)
    # adhaar number validation    
    aadhaar = form_data.get("aadhaar_number", "").strip()
    if aadhaar and len(aadhaar) == 12 and aadhaar.isdigit():
        # Normalize OCR digits (remove spaces/newlines between numbers)
        ocr_digits_only = re.sub(r'\D', '', cleaned_ocr)
        aadhaar_match = aadhaar in ocr_digits_only
        checks.append(aadhaar_match)
    else:
        checks.append(False)
    return all(checks)
from google.cloud import vision
import os

# set your path to the GCP service account key 
os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "C:/Users/YOGA/OneDrive/Desktop/Documents/immersivedata.ai_task/KYC_verification/backend/sandbox-data-ai-2025-d6a6a6316efd.json"

def extract_text_from_local(local_path: str) -> str:
    client = vision.ImageAnnotatorClient()

    with open(local_path, "rb") as image_file:
        content = image_file.read()

    image = vision.Image(content=content)
    response = client.text_detection(image=image)
    
    if response.error.message:
        raise Exception(response.error.message)

    texts = [t.description for t in response.text_annotations]
    return "\n".join(texts) if texts else ""

def extract_fields_from_ocr(ocr_text: str):
    import re
    # Aadhaar number: 12 digits, may have spaces
    aadhaar_match = re.search(r'\b\d{4}\s?\d{4}\s?\d{4}\b', ocr_text)
    aadhaar_number = aadhaar_match.group() if aadhaar_match else None

    # DOB: DD/MM/YYYY or similar
    dob_match = re.search(r'\b\d{2}/\d{2}/\d{4}\b', ocr_text)
    dob = dob_match.group() if dob_match else None

    # Name: Find line before or after 'S/O', 'D/O', 'C/O', or 'Government of India'
    name = None
    lines = ocr_text.splitlines()
    if dob:
        for i, line in enumerate(lines):
            if dob in line or "Date of Birth" in line:
                if i > 0:
                    # The name is the line right before the DOB line
                    potential_name = lines[i-1]
                    # Basic validation: ensure it looks like a name
                    if re.match(r'^[A-Za-z.\s]+$', potential_name):
                        name = potential_name
                break
    

    # Address: Find line starting with 'Address' or after 'Plot No.'
    address = None
    for line in lines:
        if re.search(r'Address', line, re.IGNORECASE):
            address = line.split(':', 1)[-1].strip()
            break
        elif re.search(r'Plot No.', line, re.IGNORECASE):
            address = line.strip()
            break

    return {
        "aadhaar_number": aadhaar_number,
        "dob": dob,
        "name": name,
        "address": address
    }


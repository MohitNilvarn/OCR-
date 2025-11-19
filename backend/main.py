from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from pydantic import BaseModel, constr, validator
import uuid, os
from datetime import datetime, timezone

import ocr
import validation
from gcp_client import upload_image_to_gcs, insert_kyc_row  # 👈 GCP helpers

app = FastAPI(title="KYC API")

# Temp directory to store Aadhaar images before upload
TMP_DIR = os.path.join(os.path.dirname(__file__), ".tmp")
os.makedirs(TMP_DIR, exist_ok=True)

# Config (use env vars ideally)
BUCKET_NAME = os.getenv("KYC_BUCKET", "kyc_image")
BQ_PROJECT = os.getenv("BQ_PROJECT", "sandbox-data-ai-2025")
BQ_DATASET = os.getenv("BQ_DATASET", "kyc_dataset")
BQ_TABLE = os.getenv("BQ_TABLE", "verification_logs")   # <-- Ensure matches your BQ table name

class KYCForm(BaseModel):
    full_name: constr(strip_whitespace=True, min_length=2)
    dob: constr(strip_whitespace=True)
    aadhaar_number: constr(min_length=12, max_length=12)
    address: str | None = None

    @validator("aadhaar_number")
    def only_digits(cls, v):
        if not v.isdigit():
            raise ValueError("Aadhaar number must be 12 digits")
        return v

@app.post("/kyc/submit")
async def submit_kyc(
    full_name: str = Form(...),
    dob: str = Form(...),
    aadhaar_number: str = Form(..., min_length=12, max_length=12),
    address: str = Form(None),
    aadhar_image: UploadFile = File(...)
):
    # ✅ Validate form fields
    try:
        form = KYCForm(
            full_name=full_name,
            dob=dob,
            aadhaar_number=aadhaar_number,
            address=address
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    # ✅ Save uploaded Aadhaar image locally
    ext = os.path.splitext(aadhar_image.filename or "")[1]
    local_path = os.path.join(TMP_DIR, f"{uuid.uuid4().hex}{ext}")
    with open(local_path, "wb") as f:
        f.write(await aadhar_image.read())

    # ✅ Perform OCR
    try:
        ocr_text = ocr.extract_text_from_local(local_path)
        ocr_fields = ocr.extract_fields_from_ocr(ocr_text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR failed: {e}")

    # ✅ Validate OCR vs submitted form
    is_valid = validation.validate_ocr(form.dict(), ocr_text)
    status = "VERIFIED" if is_valid else "FAILED"

    # ✅ Upload image to GCS
    try:
        gcs_uri = upload_image_to_gcs(local_path, BUCKET_NAME)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"GCS upload failed: {e}")
    finally:
        # cleanup local tmp file
        try:
            os.remove(local_path)
        except OSError:
            pass

    # ✅ Prepare BigQuery row (matches `verification_logs` schema)
    row = {
        "tracking_id": uuid.uuid4().hex,
        "status": status,
        "full_name": form.full_name,
        "dob": form.dob,
        "aadhaar_number": form.aadhaar_number,
        "gcs_image_uri": gcs_uri,
        "submission_timestamp": datetime.now(timezone.utc).isoformat(),
    }

    # ✅ Insert row into BigQuery
    try:
        insert_kyc_row(BQ_PROJECT, BQ_DATASET, BQ_TABLE, row)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"BigQuery insert failed: {e}")

    # ✅ API Response (can return OCR details for debugging if needed)
    return {
        "tracking_id": row["tracking_id"],
        "status": status,
        "ocr_fields": ocr_fields,
        "ocr_text_snippet": ocr_text[:200],
        "gcs_uri": gcs_uri
    }

# gcp_clients.py
import json
from google.cloud import storage, bigquery

# Initialize clients (they will use your GOOGLE_APPLICATION_CREDENTIALS env var)
storage_client = storage.Client()
bq_client = bigquery.Client()


def upload_image_to_gcs(local_path: str, bucket_name: str) -> str:
    """
    Uploads a local file to Google Cloud Storage and returns the GCS URI.
    """
    bucket = storage_client.bucket(bucket_name)
    blob_name = local_path.split("/")[-1]  # use filename as blob name
    blob = bucket.blob(blob_name)

    blob.upload_from_filename(local_path)

    gcs_uri = f"gs://{bucket_name}/{blob_name}"
    return gcs_uri


def insert_kyc_row(project: str, dataset: str, table: str, row: dict):
    """
    Inserts a row into BigQuery table in required format:
      - log_index (string)
      - user_inputs (JSON stored as string)
      - aadhaar_image (string, GCS URI)
      - ocr_text (JSON stored as string)
      - status (string)

    Example `row`:
    {
        "log_index": "uuid-123",
        "user_inputs": "{\"name\":\"Amey\",\"dob\":\"2000-01-01\"}",
        "aadhaar_image": "gs://kyc_image/file.png",
        "ocr_text": "{\"aadhaar_number\":\"1234 5678 9876\"}",
        "status": "verified"
    }
    """
    table_id = f"{project}.{dataset}.{table}"

    # ensure JSON fields are serialized as string
    if isinstance(row.get("user_inputs"), dict):
        row["user_inputs"] = json.dumps(row["user_inputs"])
    if isinstance(row.get("ocr_text"), dict):
        row["ocr_text"] = json.dumps(row["ocr_text"])

    errors = bq_client.insert_rows_json(table_id, [row])
    if errors:
        raise RuntimeError(f"BigQuery insert errors: {errors}")
    return True

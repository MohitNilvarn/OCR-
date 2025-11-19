import streamlit as st
import requests

# Set your API endpoint URL
API_URL = "http://localhost:8000/kyc/submit"  # Change to your deployed backend URL

st.title("KYC Verification")

st.write("Please fill in the details and upload your Aadhaar card image.")

# Form inputs
full_name = st.text_input("Full Name")
dob = st.text_input("Date of Birth (DD/MM/YYYY)")
aadhaar_number = st.text_input("Aadhaar Number (12 digits)")
address = st.text_area("Address (optional)")
aadhar_image = st.file_uploader("Upload Aadhaar Image", type=["jpg", "jpeg", "png"])

if st.button("Submit KYC"):
    if not full_name or not dob or not aadhaar_number or not aadhar_image:
        st.error("Please fill all required fields and upload an image.")
    elif len(aadhaar_number) != 12 or not aadhaar_number.isdigit():
        st.error("Aadhaar Number must be exactly 12 digits.")
    else:
        # Prepare payload for multipart/form-data
        files = {
            "aadhar_image": (aadhar_image.name, aadhar_image.getvalue(), aadhar_image.type)
        }
        data = {
            "full_name": full_name,
            "dob": dob,
            "aadhaar_number": aadhaar_number,
            "address": address,
        }

        with st.spinner("Submitting your KYC data..."):
            try:
                response = requests.post(API_URL, data=data, files=files)
                response.raise_for_status()
                result = response.json()

                # Clear and informative feedback
                if result["status"] == "VERIFIED":
                    st.success("Your KYC verification was successful!")
                else:
                    st.error("Your KYC verification failed. Please check your details and try again.")

                st.write(f"**Verification Status:** {result['status']}")
                st.write(f"**Tracking ID:** {result['tracking_id']}")

                ocr_fields = result.get("ocr_fields", {})
                st.write(f"**Name:** {ocr_fields.get('name', 'N/A')}")
                st.write(f"**Date of Birth:** {ocr_fields.get('dob', 'N/A')}")
                st.write(f"**Aadhaar Number:** {ocr_fields.get('aadhaar_number', 'N/A')}")

            except requests.exceptions.HTTPError as err:
                st.error(f"Error from server: {err.response.text}")
            except Exception as e:
                st.error(f"Unexpected error: {e}")

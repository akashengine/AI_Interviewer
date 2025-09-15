import streamlit as st
import os
import tempfile
import json
from dotenv import load_dotenv
from Test.DAF_Analyser import get_text_from_DAF, DAF_Analyser, merge_daf_dicts
from Test.updateVapiAgent import update_vapi_agent
from vapi_python import Vapi
import time
import re
import io
import sys
import requests

# Load environment variables
load_dotenv()

# Streamlit Cloud: promote secrets to environment (if present)
def _load_streamlit_secrets_into_env():
    try:
        secrets = st.secrets
    except Exception:
        secrets = None
    if secrets:
        for key in ("GEMINI_API_KEY", "VAPI_AGENT_ID", "VAPI_API_KEY", "VAPI_PUB_API_KEY"):
            value = secrets.get(key)
            if value and not os.getenv(key):
                os.environ[key] = str(value)

_load_streamlit_secrets_into_env()

st.set_page_config(page_title="AI UPSC Interviewer", layout="centered")
st.title("AI UPSC Interviewer Platform")
st.write("Upload your DAF-I and DAF-II PDFs and start your mock interview!")

# --- File Upload ---
daf1_file = st.file_uploader("Upload DAF-I (PDF)", type=["pdf"], key="daf1")
daf2_file = st.file_uploader("Upload DAF-II (PDF)", type=["pdf"], key="daf2")

if daf1_file and daf2_file:
    st.success("Both DAF-I and DAF-II uploaded!")
    if st.button("Analyze DAFs and Start Interview"):
        with st.spinner("Extracting and analyzing DAFs..."):
            # Save uploaded files to temp files
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp1:
                tmp1.write(daf1_file.read())
                daf1_path = tmp1.name
            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp2:
                tmp2.write(daf2_file.read())
                daf2_path = tmp2.name

            # Extract text
            try:
                daf1_text = get_text_from_DAF(daf1_path)
                daf2_text = get_text_from_DAF(daf2_path)
            except Exception as e:
                st.error(f"Error extracting text from PDFs: {e}")
                st.stop()

            # Analyze
            try:
                daf1_data = DAF_Analyser(daf1_text)
                daf2_data = DAF_Analyser(daf2_text)
                merged_daf = merge_daf_dicts(daf1_data, daf2_data)
            except Exception as e:
                st.error(f"Error analyzing DAFs: {e}")
                st.stop()

            st.subheader("Extracted & Merged DAF Data:")
            st.json(merged_daf)

        # --- Vapi Agent Setup ---
        agent_id = os.getenv("VAPI_AGENT_ID")
        vapi_api_key = os.getenv("VAPI_API_KEY")
        vapi_pub_key = os.getenv("VAPI_PUB_API_KEY")
        if not all([agent_id, vapi_api_key, vapi_pub_key]):
            st.error("Missing VAPI API keys or Agent ID in environment variables.")
            st.stop()

        with st.spinner("Updating Vapi Agent with your DAF data..."):
            update_response = update_vapi_agent(merged_daf, agent_id, vapi_api_key)
            if update_response.status_code not in [200, 201, 204]:
                st.error(f"Failed to update Vapi Agent: {update_response.text}")
                st.stop()
            st.success("Vapi Agent updated!")

        # --- Start Interview Session ---
        st.info("Starting your interview session. Please wait...")
        vapi = Vapi(api_key=vapi_pub_key)
        session_id = None
        start_session = time.time()
        old_stdout = sys.stdout
        sys.stdout = mystdout = io.StringIO()
        vapi.start(assistant_id=agent_id)
        sys.stdout = old_stdout
        output = mystdout.getvalue()
        match = re.search(r"Joining call\.\.\.\s+([a-f0-9\-]+)", output)
        if match:
            session_id = match.group(1)
        else:
            st.error("Could not extract session ID from Vapi output.")
            st.stop()

        # Wait for session to complete (simulate interview duration)
        limit = 15  # seconds (adjust as needed)
        while time.time() - start_session < limit:
            time.sleep(5)
        vapi.stop()
        st.success(f"Session complete! Session ID: {session_id}")

        # --- Extract Data from Session ---
        st.info("Fetching session summary and data...")
        url = f"https://api.vapi.ai/call/{session_id}"
        headers = {"Authorization": f"Bearer {vapi_api_key}"}
        try:
            response = requests.get(url, headers=headers)
            data = response.json()
        except Exception as e:
            st.error(f"Error fetching session data: {e}")
            st.stop()

        st.subheader("Session Data:")
        st.json(data)
        summary = data.get("summary")
        if summary:
            st.subheader("Session Summary:")
            st.write(summary)
        else:
            st.warning("No summary found in session data.")

else:
    st.info("Please upload both DAF-I and DAF-II PDFs to proceed.")

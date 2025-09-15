import os
import json
import fitz
import requests
from vapi_python import Vapi
from dotenv import load_dotenv
import time
import re
import io
import sys

load_dotenv()

def get_text_from_resume(file_path: str):
    """Extracts text from a resume PDF file."""
    text = ""
    with fitz.open(file_path) as doc:
        for page in doc:
            text += page.get_text("text")
    return text.strip()


def update_vapi_agent(resume_text: str, agent_id: str, vapi_api_key: str):
    payload = {
        "firstMessage": f"Greetings Aspirant, I am the AI Interviewer. I would be taking your interview today. Let us start with your introduction first.",
        "model": {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "messages": [
                {"content": f"Based on the information from resume provided you should ask question to the student based on the resume information about the student. Ask the student about the projects and the experience they have. The resume information is as follows: {resume_text}", "role": "system"},
            ]
        }
    }
    headers={
        "Authorization": f"Bearer {vapi_api_key}"
    }
    response = requests.patch(f"https://api.vapi.ai/assistant/{agent_id}", json=payload, headers=headers)
    return response


def main():
    vapi_api_key = os.getenv("VAPI_API_KEY")
    resume_path = input("Enter the path to the resume PDF file: ")
    resume_text = get_text_from_resume(resume_path)

    agent_id = "4df00d72-82dd-4748-bec7-76a4b2be599d"
    
    print("Updating Vapi Agent")
    response = update_vapi_agent(resume_text, agent_id, vapi_api_key)

    vapi_pub_key = os.getenv("VAPI_PUB_API_KEY")
    vapi = Vapi(api_key=vapi_pub_key)
    print("Vapi API Key authenticated")

    start_time = time.time()
    print("Starting Session:")

    # Capture stdout temporarily to extract Joining call ID
    old_stdout = sys.stdout
    sys.stdout = mystdout = io.StringIO()

    vapi.start(assistant_id=agent_id)

    sys.stdout = old_stdout  # Restore stdout
    output = mystdout.getvalue()

    # Extract call ID
    call_id = None
    match = re.search(r"Joining call\.\.\.\s+([a-f0-9\-]+)", output)
    if match:
        call_id = match.group(1)
        print("Extracted Call ID:", call_id)

    attempts = 0
    start_session = time.time()
    while True:
        attempts += 1
        limit = 15
        if time.time() - start_session > limit:
            break
        else:
            time.sleep(5)

    session = vapi.stop()
    print(attempts)
    print(session)

    print("="*100)
    print("Session Ended")
    end_time = time.time()
    print(f"Time taken: {end_time - start_time} seconds")


if __name__ == "__main__":
    main()

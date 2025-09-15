import os
from vapi_python import Vapi
from dotenv import load_dotenv
from DAF_Analyser import main as daf_analyser
from updateVapiAgent import update_vapi_agent
import time
import re
import requests
import io
import sys
load_dotenv()

def extract_data_from_session(session_id: str, vapi_api_key: str):
    url = f"https://api.vapi.ai/call/{session_id}"
    headers = {
        "Authorization": f"Bearer {vapi_api_key}"
    }
    response = requests.get(url, headers=headers)
    return response


def main():

    print("Vapi Agent Test")
    daf_data = daf_analyser()
    # print(daf_data)
    agent_id = os.getenv("VAPI_AGENT_ID")
    vapi_api_key = os.getenv("VAPI_API_KEY")

    response = update_vapi_agent(daf_data, agent_id, vapi_api_key)
    print("Vapi Agent Updated")
    # print(response.json())

    # data = response.json()
    # vapi_agent_id = data.get('id')

    print("Starting Session:")
    vapi_pub_key = os.getenv("VAPI_PUB_API_KEY")
    vapi = Vapi(api_key=vapi_pub_key)
    print("API Key authenticated")
    session_id = None
    start_session = time.time()
    old_stdout = sys.stdout
    sys.stdout = mystdout = io.StringIO()
    vapi.start(assistant_id=agent_id)
    sys.stdout = old_stdout
    output = mystdout.getvalue()
    session_id = None
    match = re.search(r"Joining call\.\.\.\s+([a-f0-9\-]+)", output)
    if match:
        session_id = match.group(1)
    attempts = 0
    while(True):
        attempts += 1
        limit = 15
        if time.time() - start_session > limit:
            break
        else:
            time.sleep(5)

    vapi.stop()
    print("Session ID: ", session_id)
    print("="*100)
    extracted_data = extract_data_from_session(session_id, vapi_api_key)
    print(extracted_data.json())
    summary = extracted_data.json().get("summary")
    

    print("Summary of the session: ")
    print("="*200)
    print(summary)
    print("="*200)
    

if __name__ == "__main__":
    main()
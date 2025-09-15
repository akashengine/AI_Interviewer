import os
import requests
from dotenv import load_dotenv
load_dotenv()

vapi_api_key = os.getenv("VAPI_API_KEY")

def extract_data_from_session(session_id: str):
    url = f"https://api.vapi.ai/call/{session_id}"
    headers = {
        "Authorization": f"Bearer {vapi_api_key}"
    }
    response = requests.get(url, headers=headers)
    return response


# def main(session_id: str):
def main():
    session_id = input("Enter the session ID: ")
    # print(session_id)
    extracted_data = extract_data_from_session(session_id)
    print("Summary of the session: ")
    print("="*200)
    summary = extracted_data.json().get("summary")
    print(summary)
    print("="*200)
    # return summary
    

if __name__ == "__main__":
    main()
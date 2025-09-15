# AI UPSC Interviewer

A web-based platform to simulate the UPSC Civil Services Personality Test (final interview) using AI. Upload your DAF-I and DAF-II PDFs, and the app will:

- Extract and analyze your DAFs using Gemini AI
- Merge the information from both forms
- Update a Vapi AI agent with your personalized data
- Start a mock interview session
- Display the session summary and extracted data

---

## Features
- **DAF Upload:** Upload DAF-I and DAF-II in PDF format
- **DAF Analysis:** Extracts and merges candidate data using Gemini AI
- **AI Interview:** Personalized interview session using Vapi AI
- **Session Summary:** View the summary and extracted data after the interview

---

## Setup Instructions

### 1. Clone the Repository
```bash
git clone <your-repo-url>
cd AI_Interviewer
```

### 2. Install Dependencies
Make sure you have Python 3.10+ installed.

```bash
pip install -r requirements.txt
```
*Note: Add `streamlit` to your `requirements.txt` if not already present.*

### 3. Environment Variables
Create a `.env` file in the project root with the following keys:

```
GEMINI_API_KEY=your_gemini_api_key
VAPI_AGENT_ID=your_vapi_agent_id
VAPI_API_KEY=your_vapi_api_key
VAPI_PUB_API_KEY=your_vapi_public_api_key
```

---

## Usage

Run the Streamlit app:

```bash
streamlit run main.py
```

1. Upload your DAF-I and DAF-II PDFs.
2. Click "Analyze DAFs and Start Interview".
3. Wait for the analysis and interview session to complete.
4. View your session summary and extracted data on the web page.

---

## Project Structure

```
AI_Interviewer/
├── main.py                # Streamlit app entry point
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (not committed)
├── Test/
│   ├── DAF_Analyser.py    # DAF extraction and analysis logic
│   ├── updateVapiAgent.py # Vapi agent update logic
│   └── ...
└── README.md              # This file
```

---

## Credits
- **Vapi AI** for interview session simulation
- **Gemini AI** for DAF analysis
- **Streamlit** for the web UI

---

## License
MIT License (add your license if different)

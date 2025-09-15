import os
import json
import time
from google import genai
from google.genai import types as gtypes
from pydantic import BaseModel
import fitz
from dotenv import load_dotenv
load_dotenv()

MODEL_NAME = "gemini-2.5-pro"
gemini_api_key = os.getenv("GEMINI_API_KEY")

class student_data(BaseModel):
    Name: str
    DOB: str | None
    Gender: str | None
    Address: str
    Area: str
    Marital_Status: str | None
    Mother_Tongue: str | None
    Community: str | None
    Religion: str | None
    Optional_Subject: str | None
    Language_Medium: str | None
    Father_Name: str
    Mother_Name: str
    Father_Occupation: str
    Mother_Occupation: str
    Father_Income: str
    Mother_Income: str
    Hobbies: str | None
    Number_of_attempts: int | None
    Employment_Status: str | None
    Educational_qualification: str | None

def get_text_from_DAF(file_path: str):
    """Extracts text from a DAF PDF file."""
    text = ""
    with fitz.open(file_path) as doc:
        for page in doc:
            text += page.get_text("text")
    return text.strip()

DAF_Analyser_prompt = """
SYSTEM / TASK
You are an expert UPSC DAF analyst. Read the candidate’s Detailed Application Form (DAF – I or II) and output a single, valid JSON object. Extract ONLY what is explicitly present in the DAF; never add external facts or assumptions. If an item is missing/unclear, set it to "Not stated". If two DAF fields conflict, set "Conflict" and include brief notes.

INPUTS YOU WILL RECEIVE
- RAW_DAF_TEXT: the complete DAF content (verbatim).

OUTPUT RULES (IMPORTANT)
- If the information is not present in the DAF, set it to "NA".
- Output MUST be a single JSON object, UTF-8, with double-quoted keys/strings.
- Do NOT include explanations, headings, code fences, or any text outside JSON.
- Mask emails/phones as "abc***@***" and "******" respectively.

JSON SCHEMA (use these exact keys; arrays where natural)
{    
    Name: str
    DOB: str
    Gender: str
    Address: str
    Area: str
    Marital_Status: str
    Mother_Tongue: str
    Community: str
    Religion: str
    Optional_Subject: str
    Language_Medium: str
    Father_Name: str
    Mother_Name: str
    Father_Occupation: str
    Mother_Occupation: str
    Father_Income: str
    Mother_Income: str
    Hobbies: str
    Number_of_attempts: int
    Employment_Status: str
    Educational_qualification: str
}


PROCESS
1) Parse RAW_DAF_TEXT end-to-end.
2) Populate the JSON strictly from the DAF text; never insert outside knowledge.
3) Use "Not stated" where data is absent; use "Conflict" with a short note where entries disagree.
4) Return ONLY the JSON object (no preface, no backticks, no comments).
"""


def build_config():
    return gtypes.GenerateContentConfig(
        temperature=0.4,
        thinking_config=gtypes.ThinkingConfig(thinking_budget=2048),  # required for 2.5 Pro
        response_mime_type="application/json",
        response_schema=student_data,
    )

# Old Code

# def DAF_Analyser(daf_text: str):
#     """Analyses the DAF text and returns the student data."""
#     client = genai.Client(api_key=gemini_api_key)
#     response_data = client.models.generate_content(
#         model=MODEL_NAME,
#         contents=daf_text,
#         config=build_config(),
#     )
#     try:
#         wrapper = student_data.model_validate_json(response_data.text)
#         return wrapper
#     except Exception as e:
#         print(f"Error: {e}")
#         return None


# New Code
def DAF_Analyser(daf_text: str):
    """Analyses the DAF text and returns the student data (validated JSON)."""
    client = genai.Client(api_key=gemini_api_key)

    response_data = client.models.generate_content(
        model=MODEL_NAME,
        contents=DAF_Analyser_prompt + daf_text,
        config=build_config(),
    )

    try:
        # Pydantic will validate against your schema
        wrapper = student_data.model_validate_json(response_data.text)
        return wrapper.model_dump()
    except Exception as e:
        print("❌ Error parsing response:", e)
        print("Raw model output was:\n", response_data.text)
        return None



def merge_daf_dicts(d1, d2):
    """
    Merge two DAF-style flat dicts into one enriched dict.

    Field-aware rules:
      - Missing-like values: {"Not Mentioned", "", None, "N/A", "NA", "None"} are ignored.
      - Hobbies: union of comma-separated items (preserves first-seen casing/order).
      - Number_of_attempts: prefer non-zero; if both non-zero and differ, take max; else "Not Mentioned".
      - Father_Income / Mother_Income: normalize money strings (e.g., "RS.636000" → 636000 int); if both parse and differ, take max.
      - Generic conflicts: if both present and unequal strings, keep the more informative (longer non-space) string; else keep d1’s value.
    """
    import re

    MISSING_MARKERS = {"Not Mentioned", "Not stated", "n/a", "na", "none", ""}

    LIST_LIKE_FIELDS = {"Hobbies"}
    NUMERIC_PRIORITY_FIELDS = {"Number_of_attempts"}
    MONEY_FIELDS = {"Father_Income", "Mother_Income"}

    def is_missing(val):
        if val is None:
            return True
        if isinstance(val, str):
            return val.strip().lower() in MISSING_MARKERS
        return False

    def values_equal(a, b):
        if isinstance(a, str) and isinstance(b, str):
            return a.strip().lower() == b.strip().lower()
        return a == b

    def more_informative(a, b):
        a_len = len(a.replace(" ", "")) if isinstance(a, str) else 0
        b_len = len(b.replace(" ", "")) if isinstance(b, str) else 0
        return a if a_len >= b_len else b

    def normalize_money(val):
        if val is None:
            return None
        if isinstance(val, (int, float)):
            return int(val)
        if isinstance(val, str):
            digits = re.sub(r"[^\d]", "", val)
            return int(digits) if digits else None
        return None

    def merge_money(a, b):
        ai = normalize_money(a)
        bi = normalize_money(b)
        if ai is None and bi is None:
            if not is_missing(a):
                return a
            if not is_missing(b):
                return b
            return "Not Mentioned" or "Not stated"
        if ai is None:
            return bi
        if bi is None:
            return ai
        return ai if ai == bi else max(ai, bi)

    def split_listish(x):
        if is_missing(x):
            return []
        if isinstance(x, str):
            return [p.strip() for p in x.split(",") if p.strip()]
        return [str(x).strip()] if x is not None else []

    def merge_hobbies(a, b):
        out, seen = [], set()
        for item in split_listish(a) + split_listish(b):
            key = item.lower()
            if key and key not in seen:
                seen.add(key)
                out.append(item)
        return ", ".join(out) if out else "Not Mentioned" or "Not stated"

    def to_int(x):
        if x is None:
            return None
        try:
            return int(x)
        except Exception:
            s = re.sub(r"[^\d-]", "", str(x))
            try:
                return int(s) if s else None
            except Exception:
                return None

    def merge_attempts(a, b):
        ai, bi = to_int(a), to_int(b)
        if ai is None and bi is None:
            return "Not Mentioned" or "Not stated"
        if ai is None:
            return bi if bi is not None else "Not Mentioned" or "Not stated"
        if bi is None:
            return ai
        if ai == 0 and bi != 0:
            return bi
        if bi == 0 and ai != 0:
            return ai
        return max(ai, bi)

    def merge_scalar(a, b):
        if is_missing(a) and is_missing(b):
            return "Not Mentioned" or "Not stated"
        if is_missing(a):
            return b
        if is_missing(b):
            return a
        if values_equal(a, b):
            return a
        if isinstance(a, str) and isinstance(b, str):
            return more_informative(a, b)
        return a  # deterministic fallback

    keys = set(d1.keys()) | set(d2.keys())
    merged = {}
    for k in keys:
        v1 = d1.get(k)
        v2 = d2.get(k)
        if k in MONEY_FIELDS:
            merged[k] = merge_money(v1, v2)
        elif k in NUMERIC_PRIORITY_FIELDS:
            merged[k] = merge_attempts(v1, v2)
        elif k in LIST_LIKE_FIELDS:
            merged[k] = merge_hobbies(v1, v2)
        else:
            merged[k] = merge_scalar(v1, v2)
    return merged



def main():
    print("DAF Analyser")
    file_path = input("Enter the path of the DAF - I file: ")
    file_path2 = input("Enter the path of the DAF - II file: ")
    start_time = time.time()
    daf_text = get_text_from_DAF(file_path)
    daf_text2 = get_text_from_DAF(file_path2)
    # print(daf_text)
    print("Analysing DAF - I")
    student_data = DAF_Analyser(daf_text)
    print("Analysing DAF - I completed")
    # print("="*100)
    # print(type(student_data))
    # print("="*100)
    # print(student_data)
    print("Analysing DAF - II")
    student_data2 = DAF_Analyser(daf_text2)
    print("Analysing DAF - II completed")
    print("Merging DAF - I and DAF - II")
    final_student_data = merge_daf_dicts(student_data, student_data2)
    print("Merging DAF - I and DAF - II completed")
    end_time = time.time()
    print(f"Time taken: {end_time - start_time} seconds")
    # print("Final DAF Analysis :")
    # print("="*100)
    # print(final_student_data)
    # print("="*100)
    
    return final_student_data

if __name__ == "__main__":
    main()


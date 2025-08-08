import os
import io
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
import google.generativeai as genai
from google.generativeai import GenerativeModel
import docx2txt
import fitz  # PyMuPDF

# === CONFIGURATION ===
GEMINI_API_KEY = "AIzaSyAzJ9jEQGrfJQZ22v8jdExFtzsxVsYIzbg"
FOLDER_ID = '1AQ3f7NkqEiKPlBMbcAE32PKVa1Ezzhe9'
CACHE_FILE = 'drive_cache.json'

# === CREDENTIALS ===
CREDENTIALS_INFO = {
    "type": "service_account",
    "project_id": "supportbot-466812",
    "private_key_id": "669347418dd4011a17e71187cb1699e253143561",
    "private_key": """-----BEGIN PRIVATE KEY-----
MIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQDV7RZmKyRKJ+vi
Na3jD7UKzPxiUyLHHdwTlUI5XE/JdyhfMw6ztANBnyUbBPNHAhNat5WPYgSrXJUn
M3chpQ4ZjNCtQdBAYF/YzWzoYFtLAIi+sexEPegjCGCXF7DRx1Dw3f4mIXhiFXzy
0/r0LFmhfKPkll+cMffGKG6QBT23RtHQVuyMqYFcod1sxVGAOfRn5942satZM+SK
p64S48eGInlD9Pqymj+upOhr6kdj1A/7XnTz4ZxemV5SVGO0ikbkj2xqtd+bfTAD
q9iRkZxiqtHKXgZjUbN+2NYLxUGXWfLDWWtXT1T3t9eHRLvk1dYMugZQCLlVnoNr
AXTg4lCtAgMBAAECggEAB0RLEX3MeS3+YXj1ui1rafC11gua6W0Gb8fb/KGgUc8K
/29D9y8mbF4HXz6XNCwW4J41DC5sZPth7N34ewHluh2ooDbVgYpRVyz+bEck2SX6
GMUBQ8qSjk+xI3ctJqmAz13LGoJ8JpP/FZFfCFi4hreUKnMNNmITV5dCAjRoLBSO
cmF5U9TJMRjwdAbuskYx+oJpNQi1zEj6Qc5BBUh0dz432cbmLoCBOVeNuUZz4VEz
yGhbkMcahPIlT6YBUBVtHUN+OY7di4JiBPxzeCDeiNjXw+VJZrNRD/goiQFOVvGL
Tt5U3Y6am5af1t2XLFo9dJ/Ky3l9OTXsK8lF5bqcRQKBgQD4RVA3Th1f/ZhlGaC7
3MFyEFH1w0+Aahkd31BdK86CBwUffprDAJGGFEc22x84EV6Q/uGMRhiyK1OLpPC+
1DEPpLclAOxfFvkikEgvV526RxlsIFBIhUsOc3/sDc7mjrWDMK84fVNz1ehK8tdI
Da4DHWaSQ+q5QYmG5olVwaGb1wKBgQDclg1ADZ2nH3QBm9Ike8mHKOwSPAMEko9j
BG0AOuHUN015+EcQdZVNaT45QWGF+f74t8wY0qTdULQqMEMgzo3t6zVScmDYcfDq
CT3YNyGBdAYpKVLAAfWnIJiKLuBId88doGng5X+TJNfHj7t7qqa7CBz9aWQLISDm
4tQPsIwHGwKBgGjkmAyVw1FwCngEiOV2UoDHpmkoWKmPqgb197U1se073A0/Z1Gm
JtW4MZJap+j/Za3rEg46+2ojZgvk5xYo/oV2eS54ImXWhfH1dZoS8X/nVDVbva+2
KUz0vYJVHypH9yZzZkR+psiVAqzPxucZaIDGZjS73yrgJqPJORLzWT1HAoGBAJg6
xbIqs14eisSBcKjU9ONeDm0XFU4WhvXinAbInAkEkWdXPFPTkdH2i4af5Fm9iYTD
8wo+dKB3jZ5/6BO/+Jr087uOS9+T4prg/dk1Ut4v4ACQEBeKQqmwCRVz/DyG0lyz
093tA/ncNz31p4FU5/OzSa5pCS3VEwvEBm09faV5AoGAJfEW3vku3F8BjoQM9dzs
xlXm3yy2Iy1ZRCWu8DAng8ANiBJmnYBmLVSK+2rowpweyMwAjNvcCcGwTda9TIOK
qDl9OsBe+7OZAxEkocEjcPx1FJ+5XXUPsiQfy0du/h2kx+dKovSKg7acUrbkDSuu
i/zfK8imJBt8ZRqCPSVBMw0=
-----END PRIVATE KEY-----""",
    "client_email": "supportbot@supportbot-466812.iam.gserviceaccount.com",
    "client_id": "115206845573048931896",
    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
    "token_uri": "https://oauth2.googleapis.com/token",
    "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
    "client_x509_cert_url": "https://www.googleapis.com/robot/v1/metadata/x509/supportbot%40supportbot-466812.iam.gserviceaccount.com",
    "universe_domain": "googleapis.com"
}

# === INIT APIs ===
SCOPES = ['https://www.googleapis.com/auth/drive.readonly']
credentials = service_account.Credentials.from_service_account_info(
    CREDENTIALS_INFO, scopes=SCOPES
)
drive_service = build('drive', 'v3', credentials=credentials)
genai.configure(api_key=GEMINI_API_KEY)
model = GenerativeModel('gemini-1.5-flash')

# === Load/save cache ===
def load_cache():
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_cache(cache):
    with open(CACHE_FILE, 'w', encoding='utf-8') as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)

# === Recursive Drive fetch ===
def get_all_files_recursive(folder_id):
    all_files = []

    def traverse(fid):
        results = drive_service.files().list(
            q=f"'{fid}' in parents and trashed = false",
            fields="files(id, name, mimeType, parents, webViewLink)",
            includeItemsFromAllDrives=True,
            supportsAllDrives=True
        ).execute()
        for item in results.get('files', []):
            if item['mimeType'] == 'application/vnd.google-apps.folder':
                traverse(item['id'])
            else:
                all_files.append(item)

    traverse(folder_id)
    return all_files

# === Text extraction ===
def extract_text(file):
    mime = file['mimeType']
    file_id = file['id']
    file_name = file['name']

    try:
        if mime == 'application/vnd.google-apps.document':
            export = drive_service.files().export(fileId=file_id, mimeType='text/plain').execute()
            return export.decode('utf-8')

        elif mime == 'application/pdf':
            request = drive_service.files().get_media(fileId=file_id)
            fh = io.BytesIO()
            MediaIoBaseDownload(fh, request).next_chunk()
            doc = fitz.open(stream=fh.getvalue(), filetype='pdf')
            return "\n".join(page.get_text() for page in doc)

        elif mime == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document':
            request = drive_service.files().get_media(fileId=file_id)
            fh = io.BytesIO()
            MediaIoBaseDownload(fh, request).next_chunk()
            with open("temp.docx", "wb") as f:
                f.write(fh.getvalue())
            text = docx2txt.process("temp.docx")
            os.remove("temp.docx")
            return text

        elif mime == 'text/plain':
            request = drive_service.files().get_media(fileId=file_id)
            fh = io.BytesIO()
            MediaIoBaseDownload(fh, request).next_chunk()
            return fh.getvalue().decode('utf-8')

    except Exception as e:
        print(f"⚠️ Error reading {file_name}: {e}")
        return ""

    return ""

# === Step 1: Match based on name + content snippet ===
def ask_gemini_to_pick_best_files(file_info_list, user_query):
    joined_files = ""
    for item in file_info_list:
        snippet = item['content'][:300].replace('\n', ' ').replace('\r', '')
        joined_files += f"- {item['name']} :: {snippet}\n"

    prompt = f"""
You are a file search assistant. A user asked: "{user_query}"

Here is a list of files with their content previews:
{joined_files}

Choose the most relevant file(s). Respond with ONLY the exact file name(s), one per line. No links or explanations.

If nothing matches, reply with "NONE".
"""
    try:
        response = model.generate_content(prompt)
        matched_names = response.text.strip().splitlines()
        return [name.strip() for name in matched_names if name.strip().lower() != "none"]
    except Exception as e:
        print(f"❌ Gemini error: {e}")
        return []

# === Step 2: Provide content and ask for ACTIONS ===
def ask_gemini_for_actions(full_content, user_query, agent_type="TIBCO"):
    if agent_type.upper() == "TIBCO":
        prompt = f"""
You are a TIBCO technical support expert. A user asked: "{user_query}"

Here is the content of the most relevant TIBCO document:
\"\"\"
{full_content}
\"\"\"

Based on this TIBCO documentation, provide **specific TIBCO actions**:

**TIBCO Problem Analysis**
[What the TIBCO issue is based on the document]

**TIBCO Solution Steps**
1. [First TIBCO-specific step]
2. [Second TIBCO-specific step]
3. [Continue with TIBCO steps]

**TIBCO Technical Details**
- Commands: [exact TIBCO commands]
- Configuration: [TIBCO settings]
- Files/Paths: [TIBCO file paths]

**TIBCO Best Practices**
[Important TIBCO considerations]
"""
    else:
        prompt = f"""
You are a helpful assistant. A user asked: "{user_query}"

Here is the content of the most relevant document:
\"\"\"
{full_content}
\"\"\"

Based on this, what **specific actions** should the user take to solve their issue?
Respond clearly in simple steps.
"""
    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return f"⚠️ Gemini failed to generate action plan: {e}"

# === MAIN ===
def handle_user_query(user_input, agent_type="TIBCO"):
    print(f"\n🔎 Searching for: {user_input}")

    all_files = get_all_files_recursive(FOLDER_ID)
    cache = load_cache()
    updated_cache = {}

    file_info = []
    for file in all_files:
        file_id = file['id']
        file_name = file['name']
        web_link = file['webViewLink']

        if file_id in cache:
            content = cache[file_id]['content']
        else:
            content = extract_text(file)

        updated_cache[file_id] = {
            'name': file_name,
            'link': web_link,
            'content': content
        }

        file_info.append({
            'name': file_name,
            'link': web_link,
            'content': content
        })

    save_cache(updated_cache)

    matched_names = ask_gemini_to_pick_best_files(file_info, user_input)
    if not matched_names:
        print("❌ Gemini could not find a matching file.")
        return None

    results = []
    for item in file_info:
        if item['name'] in matched_names:
            print(f"\n📄 {item['name']}\n🔗 {item['link']}")
            action_plan = ask_gemini_for_actions(item['content'], user_input, agent_type)
            print(f"\n📝 Actions to take:\n{action_plan}")
            results.append({
                'name': item['name'],
                'link': item['link'],
                'content': item['content'],
                'action_plan': action_plan
            })
    
    return results

# === CLI ===
if __name__ == '__main__':
    while True:
        query = input("\n🧠 Ask your document question (or type 'exit'): ").strip()
        if query.lower() == 'exit':
            print("👋 Goodbye!")
            break
        handle_user_query(query)
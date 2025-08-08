# Workato Agent Configuration

GOOGLE_API_KEY = "AIzaSyAzJ9jEQGrfJQZ22v8jdExFtzsxVsYIzbg"

# Google Drive Configuration
FOLDER_ID = '1AQ3f7NkqEiKPlBMbcAE32PKVa1Ezzhe9'
CACHE_FILE = 'drive_cache.json'

# Legacy paths (for backward compatibility)
DOCS_DIRECTORY = None  # Now using Google Drive
VECTOR_DB_SOURCE_PDF = None  # Now using Google Drive
EXCEL_PATH = r'C:\Users\Public\L1-Support_Bot\L1_support_Chatbot\JSW_Issue_Tracker.json'

# Agent Settings
AGENT_NAME = "Workato"
AGENT_ICON = "fas fa-link"
GREETING_MESSAGE = "👋 Hello! I'm your Workato support assistant. What can I assist you with today?"

# Model Configuration
MODEL_NAME = "gemini-1.5-flash"
TEMPERATURE = 0.1
MAX_OUTPUT_TOKENS = 1500
EMBEDDINGS_MODEL = "models/embedding-001"

# Flask Configuration
DEBUG = True
HOST = '0.0.0.0'
PORT = 5001
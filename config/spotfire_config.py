# Tibco Spotfire Configuration
GOOGLE_API_KEY = "AIzaSyAzJ9jEQGrfJQZ22v8jdExFtzsxVsYIzbg"

# Google Drive Configuration
FOLDER_ID = '1AQ3f7NkqEiKPlBMbcAE32PKVa1Ezzhe9'
CACHE_FILE = 'drive_cache.json'

# Local Excel knowledge base
EXCEL_KB_PATH = r"C:\Users\wannerkar.k_isteer\Support Bot\support_bot\data\spotfire_issues_200.json"

# Agent Settings
AGENT_NAME = "Tibco Spotfire"
AGENT_ICON = "fas fa-chart-bar"
GREETING_MESSAGE = "📊 Hello! I'm your Tibco Spotfire assistant. Ready to help with data visualization challenges!"

# Model Configuration
MODEL_NAME = "gemini-1.5-flash"
TEMPERATURE = 0.01
MAX_OUTPUT_TOKENS = 250
EMBEDDINGS_MODEL = "models/embedding-001"

# Vector DB Configuration
VECTOR_DB_DIR = "vector_db_spotfire"
CACHE_DIR = "response_cache_spotfire"

# Flask Configuration
DEBUG = True
HOST = '0.0.0.0'
PORT = 5002
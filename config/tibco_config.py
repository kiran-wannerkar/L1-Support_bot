# TIBCO Agent Configuration
GOOGLE_API_KEY = "AIzaSyBrqyMWenkH4hSQjBDs1lxoHqOdT9Gxe0Q"

# Google Drive Configuration
FOLDER_ID = '1AQ3f7NkqEiKPlBMbcAE32PKVa1Ezzhe9'
CREDENTIALS_FILE = 'credentials.json'
CACHE_FILE = 'drive_cache.json'

# Project-specific knowledge base paths (legacy - kept for compatibility)
PROJECT_CONFIGS = {
    'jsw': {
        'FOLDER_ID': FOLDER_ID,
        'CREDENTIALS_FILE': CREDENTIALS_FILE,
        'CACHE_FILE': CACHE_FILE,
        'EXCEL_PATH': 'JSW_Issue_Tracker.json'
    },
    'ni': {
        'FOLDER_ID': FOLDER_ID,
        'CREDENTIALS_FILE': CREDENTIALS_FILE,
        'CACHE_FILE': CACHE_FILE,
        'EXCEL_PATH': 'JSW_Issue_Tracker.json'
    }
}

# Default paths (for backward compatibility)
DOCS_DIRECTORY = None  # Now using Google Drive
VECTOR_DB_SOURCE_PDF = None  # Now using Google Drive
EXCEL_PATH = PROJECT_CONFIGS['jsw']['EXCEL_PATH']

# Agent Settings
AGENT_NAME = "TIBCO"
AGENT_ICON = "fas fa-cogs"
GREETING_MESSAGE = "👋 Hello! I'm your TIBCO support assistant. What can I assist you with today?"

# Model Configuration - Optimized for speed
MODEL_NAME = "gemini-1.5-flash"
TEMPERATURE = 0.1
MAX_OUTPUT_TOKENS = 200  # Reduced for faster response
EMBEDDINGS_MODEL = "models/embedding-001"

# Fallback Model Configuration - Speed optimized
FALLBACK_ENABLED = True
FALLBACK_TEMPERATURE = 0.1  # Lower for faster, more direct responses
FALLBACK_MAX_TOKENS = 150  # Reduced for speed
FALLBACK_TIMEOUT = 10  # seconds

# Performance Optimization - Speed focused
SEARCH_TIMEOUT = 5  # Reduced timeout
MAX_SEARCH_RESULTS = 1  # Single result for speed
CACHE_ENABLED = True
PARALLEL_SEARCH = False
FAST_MODE = True  # Skip complex processing

# Vector DB Configuration - Enabled for proper search flow
VECTOR_DB_CACHE_ENABLED = True
VECTOR_DB_PERSIST = True  # Keep existing vector DBs
SKIP_VECTOR_DB_SEARCH = False  # Enable vector DB search
SKIP_GOOGLE_DRIVE = False  # Enable Google Drive search

# Response Source Tracking
TRACK_RESPONSE_SOURCE = True
SOURCE_LABELS = {
    'google_drive': '☁️ Google Drive',
    'json_data': '📊 JSON Database',
    'pdf_vector': '📋 PDF Knowledge Base',
    'llm_fallback': '🤖 AI Assistant',
    'excel_data': '📈 Excel Database',
    'docs_vector': '📁 Document Library'
}

# Flask Configuration
DEBUG = True
HOST = '0.0.0.0'
PORT = 5008




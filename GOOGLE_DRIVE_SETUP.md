# Google Drive Integration Setup

## Overview
The chatbot has been updated to use Google Drive for document search instead of local file paths. All agents (TIBCO, Spotfire, Workato) now use the same Google Drive search functionality.

## Configuration Changes

### Updated Files:
1. `config/tibco_config.py` - Updated to use Google Drive configuration
2. `config/spotfire_config.py` - Added Google Drive configuration  
3. `config/workato_config.py` - Updated to use Google Drive configuration
4. `src/utils/google_drive_search.py` - New Google Drive search module
5. All agent files updated to use Google Drive search as first step in linear search

### Google Drive Configuration:
```python
FOLDER_ID = '1AQ3f7NkqEiKPlBMbcAE32PKVa1Ezzhe9'
CACHE_FILE = 'drive_cache.json'
```

## Required Files

### 1. Credentials (Embedded)
Credentials are now embedded directly in the code (`src/utils/google_drive_search.py`). No external credentials file needed.

### 2. Dependencies
Install the new dependencies:
```bash
pip install google-api-python-client google-auth google-auth-oauthlib google-auth-httplib2 docx2txt PyMuPDF
```

## How It Works

### Linear Search Order (Updated):
1. **Google Drive Search** - Searches documents in the specified Google Drive folder
2. **Excel Vector DB** - Searches local Excel knowledge bases
3. **PDF Vector DB** - Searches local PDF vector databases  
4. **LLM Fallback** - Uses general AI knowledge

### Google Drive Search Process:
1. Recursively fetches all files from the Google Drive folder
2. Extracts text from supported formats (PDF, DOCX, Google Docs, TXT)
3. Uses Gemini AI to match relevant files based on user query
4. Generates action plans for matched documents
5. Returns formatted response with document links

### Supported File Types:
- Google Docs (`application/vnd.google-apps.document`)
- PDF files (`application/pdf`)
- Word documents (`.docx`)
- Plain text files (`.txt`)

## Cache System
- Document content is cached in `drive_cache.json` to improve performance
- Cache is automatically updated when new files are added to the Drive folder
- Cache persists between application restarts

## Error Handling
- Graceful fallback to other search methods if Google Drive search fails
- Detailed logging for troubleshooting
- Handles API quota limits and network issues

## Testing
Run the Google Drive search module directly:
```bash
python src/utils/google_drive_search.py
```

This will start an interactive CLI for testing the Google Drive search functionality.
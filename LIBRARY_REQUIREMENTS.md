# L1 Support Bot - Library Requirements Documentation

## Core Libraries by Feature

### 1. API Key Integration
```python
# Google Generative AI Integration
google-generativeai==0.3.2
langchain-google-genai==0.0.6

# Environment & Configuration
python-dotenv==1.0.0  # For .env files (optional)
```

### 2. PDF & DOCX Parsing
```python
# PDF Processing
PyPDF2==3.0.1          # Basic PDF text extraction
PyMuPDF==1.23.14       # Advanced PDF processing with images (fitz)

# DOCX Processing  
python-docx==1.1.0     # Word document processing
```

### 3. LangChain Text Splitter
```python
# Core LangChain
langchain==0.1.0
langchain-core==0.1.0
langchain-community==0.0.10

# Text Processing
tiktoken==0.5.2        # Token counting for text splitting
```

### 4. Chroma & FAISS Integration
```python
# Vector Databases
chromadb==0.4.22       # Primary vector database
faiss-cpu==1.7.4       # Alternative vector database
sentence-transformers==2.2.2  # For embeddings
```

### 5. Contextual Retrieval
```python
# Embeddings & Similarity Search
langchain-google-genai==0.0.6  # Google embeddings
numpy==1.24.3          # Vector operations
scikit-learn==1.3.2    # Additional similarity metrics
```

### 6. Contextual QA & General QA
```python
# LLM Chains & Prompts
langchain==0.1.0
langchain-core==0.1.0
google-generativeai==0.3.2
```

### 7. Conversation Memory
```python
# Memory Management
langchain==0.1.0       # ConversationBufferMemory
redis==5.0.1           # Optional: Redis for persistent memory
```

### 8. Query Analyzer
```python
# Text Analysis
langchain==0.1.0       # Built-in query analysis
spacy==3.7.2           # Advanced NLP (optional)
nltk==3.8.1            # Natural language processing
```

### 9. Dynamic Clarification
```python
# Same as QA libraries
langchain==0.1.0
google-generativeai==0.3.2
```

### 10. Chat Endpoint (Flask Web Server)
```python
# Web Framework
flask==2.3.3
flask-cors==4.0.0      # Cross-origin requests

# Request Handling
requests==2.31.0
```

### 11. PDF/DOCX Web Viewer
```python
# File Serving & Processing
flask==2.3.3          # File serving endpoints
PyPDF2==3.0.1         # PDF processing
python-docx==1.1.0    # DOCX processing
```

### 12. HTML/CSS Loader
```python
# Static File Serving
flask==2.3.3          # Built-in static file serving
```

### 13. Inline Image Extraction
```python
# Image Processing
PyMuPDF==1.23.14      # PDF image extraction (fitz)
Pillow==10.1.0         # Image processing
base64                 # Built-in: Base64 encoding
```

### 14. Exception Management
```python
# Logging & Error Handling
logging                # Built-in Python logging
traceback             # Built-in error tracking
```

### 15. History Management
```python
# Data Storage
json                  # Built-in: JSON storage
sqlite3               # Built-in: Local database
redis==5.0.1          # Optional: Redis for session storage
```

### 16. Front End - UI
```python
# Template Rendering
flask==2.3.3          # Jinja2 templates
```
**Frontend Technologies:**
- HTML5
- CSS3 (with Flexbox/Grid)
- JavaScript (ES6+)
- Font Awesome Icons

### 17. API Key Optimization
```python
# Rate Limiting & Caching
cachetools==5.3.2     # In-memory caching
redis==5.0.1          # Distributed caching
time                  # Built-in: Rate limiting
```

### 18. Error Screenshot
```python
# Screenshot Capabilities
selenium==4.15.2      # Web automation for screenshots
Pillow==10.1.0        # Image processing
```

### 19. Excel Integration
```python
# Excel Processing
pandas==2.1.4         # Excel file reading/writing
openpyxl==3.1.2       # Excel file format support
xlrd==2.0.1           # Legacy Excel support
```

### 20. Toggle Button
**Frontend Only:**
- CSS3 transitions
- JavaScript event handling

### 21. Config File
```python
# Configuration Management
configparser          # Built-in: INI files
pyyaml==6.0.1         # YAML configuration
python-dotenv==1.0.0  # Environment variables
```

### 22. Token Utilization Metrics
```python
# Token Counting & Monitoring
tiktoken==0.5.2       # OpenAI token counting
langchain==0.1.0      # Built-in token tracking
```

### 23. Optimize Gemini API Call
```python
# API Optimization
google-generativeai==0.3.2  # Latest Gemini API
asyncio               # Built-in: Async operations
aiohttp==3.9.1        # Async HTTP requests
```

### 24. Tibco Spotfire Integration
```python
# Same as Excel Integration
pandas==2.1.4
openpyxl==3.1.2
langchain==0.1.0      # For data analysis chains
```

## Complete requirements.txt

```txt
# Core Framework
flask==2.3.3
flask-cors==4.0.0

# LangChain Ecosystem
langchain==0.1.0
langchain-core==0.1.0
langchain-community==0.0.10
langchain-google-genai==0.0.6

# Google AI
google-generativeai==0.3.2

# Vector Databases
chromadb==0.4.22
faiss-cpu==1.7.4

# Document Processing
PyPDF2==3.0.1
PyMuPDF==1.23.14
python-docx==1.1.0

# Excel Processing
pandas==2.1.4
openpyxl==3.1.2
xlrd==2.0.1

# Image Processing
Pillow==10.1.0

# Text Processing & NLP
tiktoken==0.5.2
sentence-transformers==2.2.2
nltk==3.8.1

# Data & Math
numpy==1.24.3
scikit-learn==1.3.2

# Caching & Storage
cachetools==5.3.2
redis==5.0.1

# Configuration
pyyaml==6.0.1
python-dotenv==1.0.0

# Async Operations
aiohttp==3.9.1

# Web Automation (Optional)
selenium==4.15.2

# Utilities
requests==2.31.0
pathlib==1.0.1
```

## Installation Commands

```bash
# Install all requirements
pip install -r requirements.txt

# Install specific feature groups
pip install flask flask-cors                    # Web server
pip install langchain langchain-google-genai    # LLM integration
pip install chromadb faiss-cpu                  # Vector databases
pip install pandas openpyxl PyPDF2 python-docx # Document processing
```

## Optional Dependencies

```python
# Development & Testing
pytest==7.4.3
pytest-flask==1.3.0
black==23.11.0         # Code formatting
flake8==6.1.0          # Code linting

# Production Deployment
gunicorn==21.2.0       # WSGI server
nginx                  # Reverse proxy (system package)
```

## System Requirements

- **Python**: 3.8+
- **Memory**: 4GB+ RAM (for vector databases)
- **Storage**: 2GB+ free space (for document storage and vector indices)
- **Network**: Internet connection for Google AI API calls

## Performance Optimization Libraries

```python
# Memory Management
psutil==5.9.6          # System resource monitoring
memory-profiler==0.61.0 # Memory usage profiling

# Parallel Processing
multiprocessing        # Built-in: Parallel processing
concurrent.futures     # Built-in: Thread/process pools
```
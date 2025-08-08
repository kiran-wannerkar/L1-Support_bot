import os
import pathlib
import warnings
import logging
import base64
import docx
import time
import json
from PyPDF2 import PdfReader
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

from langchain_google_genai import GoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import Chroma, FAISS
from langchain.text_splitter import CharacterTextSplitter
from langchain_core.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain.memory import ConversationBufferMemory
from config.tibco_config import (
    GOOGLE_API_KEY, DOCS_DIRECTORY, VECTOR_DB_SOURCE_PDF, EXCEL_PATH,
    MODEL_NAME, TEMPERATURE, MAX_OUTPUT_TOKENS, EMBEDDINGS_MODEL, GREETING_MESSAGE,
    FOLDER_ID, CACHE_FILE, TRACK_RESPONSE_SOURCE, SOURCE_LABELS
)
from src.utils.google_drive_search import handle_user_query as google_drive_search

try:
    import fitz  # PyMuPDF for PDF image extraction
except ImportError:
    fitz = None

try:
    from src.utils.json_analysis import query_json_data
    JSON_AVAILABLE = True
    print("JSON analysis module loaded successfully")
except ImportError:
    JSON_AVAILABLE = False
    print("JSON analysis module not available")

try:
    from src.agents.spotfire_agent import SpotfireAgent
    SPOTFIRE_AVAILABLE = True
    print("Spotfire agent loaded successfully")
except ImportError:
    SPOTFIRE_AVAILABLE = False
    print("Spotfire agent not available")

try:
    from src.agents.workato_agent import Intelligent_WORKATO_Agent
    WORKATO_AVAILABLE = True
    print("Workato agent loaded successfully")
except ImportError:
    WORKATO_AVAILABLE = False
    print("Workato agent not available")

warnings.filterwarnings("ignore")
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
logging.getLogger().setLevel(logging.ERROR)

class Intelligent_TIBCO_Agent:
    def __init__(self):
        if not GOOGLE_API_KEY:
            raise ValueError("Google API key cannot be empty.")
        
        # Check if using Google Drive or local files
        self.use_google_drive = FOLDER_ID is not None
        if not self.use_google_drive and DOCS_DIRECTORY and not os.path.isdir(DOCS_DIRECTORY):
            raise FileNotFoundError(f"Docs folder not found: {DOCS_DIRECTORY}")
        
        # Rate limiting
        self.last_api_call = 0
        self.min_delay = 2  # 2 seconds between API calls

        self.docs_path = DOCS_DIRECTORY
        self.vector_db_pdf = VECTOR_DB_SOURCE_PDF
        self.pdf_available = VECTOR_DB_SOURCE_PDF and os.path.isfile(VECTOR_DB_SOURCE_PDF)
        
        if self.pdf_available:
            self.vector_db_path = os.path.join(os.path.dirname(VECTOR_DB_SOURCE_PDF), "support_doc_db")
        else:
            self.vector_db_path = None
            print("PDF not available, skipping PDF vector DB initialization")

        self.file_list = self._scan_for_files()
        self.model = GoogleGenerativeAI(
            model=MODEL_NAME, 
            google_api_key=GOOGLE_API_KEY, 
            temperature=TEMPERATURE, 
            max_output_tokens=400,  # Further reduced
            max_retries=0,  # No retries to avoid quota issues
            timeout=15  # Increased timeout
        )
        self.embeddings = GoogleGenerativeAIEmbeddings(model=EMBEDDINGS_MODEL, google_api_key=GOOGLE_API_KEY)

        # Initialize PDF vector DB only if PDF is available
        if self.pdf_available:
            if not os.path.exists(self.vector_db_path) or not os.listdir(self.vector_db_path):
                print("Building vector DB from support_doc.pdf...")
                self._build_vector_db_from_pdf()
            self.persistent_vector_db = Chroma(persist_directory=self.vector_db_path, embedding_function=self.embeddings)
        else:
            self.persistent_vector_db = None

        self.memory = ConversationBufferMemory(memory_key="chat_history", return_messages=True)
        self.qa_chain_with_context = self._setup_qa_chain_with_context()
        self.general_qa_chain = self._setup_general_qa_chain()
        self.exact_solution_chain = self._setup_exact_solution_chain()
        
        # JSON analysis is now handled via direct function calls
        self.json_available = JSON_AVAILABLE
        
        # Initialize Spotfire agent if available
        if SPOTFIRE_AVAILABLE:
            try:
                self.spotfire_agent = SpotfireAgent()
                print("Spotfire agent initialized successfully")
            except Exception as e:
                print(f"Failed to initialize Spotfire agent: {e}")
                self.spotfire_agent = None
        else:
            self.spotfire_agent = None
            
        # Initialize Workato agent if available
        if WORKATO_AVAILABLE:
            try:
                self.workato_agent = Intelligent_WORKATO_Agent()
                print("Workato agent initialized successfully")
            except Exception as e:
                print(f"Failed to initialize Workato agent: {e}")
                self.workato_agent = None
        else:
            self.workato_agent = None
        
        # Test vector DB
        self._test_vector_db()
    
    def _format_response_with_source(self, response, source_key):
        """Format response with source information if tracking is enabled"""
        if not TRACK_RESPONSE_SOURCE:
            return response
        
        source_label = SOURCE_LABELS.get(source_key, '📄 Unknown Source')
        return f"**Source: {source_label}**\n\n{response}"

    def _rate_limit(self):
        """Ensure minimum delay between API calls"""
        current_time = time.time()
        time_since_last = current_time - self.last_api_call
        if time_since_last < self.min_delay:
            sleep_time = self.min_delay - time_since_last
            print(f"⏳ Rate limiting: waiting {sleep_time:.1f}s...")
            time.sleep(sleep_time)
        self.last_api_call = time.time()
    
    def _scan_for_files(self):
        return [
            os.path.join(root, file)
            for root, _, files in os.walk(self.docs_path)
            for file in files
            if file.lower().endswith((".pdf", ".docx"))
        ]

    def _load_and_process_document(self, file_path):
        try:
            if file_path.lower().endswith(".pdf"):
                pdf_reader = PdfReader(file_path)
                text = "".join(page.extract_text() or "" for page in pdf_reader.pages)
            elif file_path.lower().endswith(".docx"):
                doc = docx.Document(file_path)
                text = "\n".join(para.text for para in doc.paragraphs)
            else:
                return None
        except Exception as e:
            print(f"Error reading file {file_path}: {e}")
            return None

        if not text.strip():
            return None

        splitter = CharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
        return splitter.split_text(text)

    def _build_vector_db_from_pdf(self):
        chunks = self._load_and_process_document(self.vector_db_pdf)
        if not chunks:
            raise RuntimeError("No text extracted from the support PDF.")

        Chroma.from_texts(
            texts=chunks,
            embedding=self.embeddings,
            persist_directory=self.vector_db_path,
            metadatas=[{"source": os.path.basename(self.vector_db_pdf)}] * len(chunks),
        ).persist()

    def _setup_qa_chain_with_context(self):
        prompt = PromptTemplate(template="""You are a TIBCO technical support expert.

**CRITICAL RULES:**
1. If the context does NOT directly address the user's question, respond EXACTLY: "CONTEXT_NOT_RELEVANT"
2. ONLY extract information that exists in the provided context
3. Do NOT add any external knowledge or assumptions
4. Be specific and technical

**Context from documentation:**
{context}

**User Question:** {question}

**Instructions:**
If the context contains relevant information, provide:

**Problem Analysis**
[What the issue is based on context]

**Solution Steps**
1. [First step from context]
2. [Second step from context]
3. [Continue with all steps mentioned]

**Technical Details**
- Commands: [exact commands from context]
- Configuration: [specific settings from context]
- Files/Paths: [mentioned in context]

**Additional Notes**
[Any warnings or important points from context]

**Remember:** Extract ONLY what's written in the context. If context doesn't match the question, respond "CONTEXT_NOT_RELEVANT".

Response:""")
        return LLMChain(llm=self.model, prompt=prompt)

    def _setup_general_qa_chain(self):
        prompt = PromptTemplate(template="""You are an intelligent TIBCO assistant.
        For general queries during conversation (like greetings, thanks, casual questions), provide friendly, contextual responses.
        Consider the conversation history to maintain context. Adjust your response depth and style based on the user's question complexity and needs.
For technical queries, provide clear, actionable guidance with:
- Situation assessment
- Step-by-step solutions
- Important considerations
- Best practices and recommendations

If user asks for summary, provide concise response in 2-3 lines based on previous conversation context.

Previous conversation: {chat_history}
User question: {question}

Response:""")
        return LLMChain(llm=self.model, prompt=prompt)

    def _setup_exact_solution_chain(self):
        prompt = PromptTemplate(template="""TIBCO assistant. Generate solution based on previous response.

Previous conversation: {chat_history}
Previous response: {previous_response}
User question: {question}

Solution:""")
        return LLMChain(llm=self.model, prompt=prompt)

    def _analyze_query(self, query):
        analysis_prompt = PromptTemplate(template="""Return JSON: {{"is_greeting": true/false, "is_vague": true/false, "type": "GENERAL", "complexity": "SIMPLE/COMPLEX"}}
Query: "{query}" """)
        try:
            result = LLMChain(llm=self.model, prompt=analysis_prompt).run(query=query)
            import json
            return json.loads(result.strip())
        except:
            return {
                'is_greeting': len(query.split()) <= 2,
                'is_vague': len(query.split()) <= 3 or len(query) <= 15,
                'type': 'GENERAL',
                'complexity': 'COMPLEX' if len(query.split()) > 10 else 'SIMPLE'
            }
    
    def _get_project_config(self, project):
        """Get project-specific configuration"""
        from config.tibco_config import PROJECT_CONFIGS
        return PROJECT_CONFIGS.get(project, PROJECT_CONFIGS['jsw'])
    
    def _get_project_docs_vector_db(self, project):
        """Get DOCS_DIRECTORY vector database"""
        if not hasattr(self, '_docs_vector_cache'):
            self._docs_vector_cache = {}
        
        if project in self._docs_vector_cache:
            return self._docs_vector_cache[project]
        
        project_config = self._get_project_config(project)
        docs_dir = project_config['DOCS_DIRECTORY']
        vector_path = f"tibco_{project}_docs_db"
        
        try:
            if os.path.exists(vector_path):
                vector_db = Chroma(persist_directory=vector_path, embedding_function=self.embeddings)
                self._docs_vector_cache[project] = vector_db
                return vector_db
            elif os.path.exists(docs_dir):
                vector_db = self._build_docs_vector_db(docs_dir, vector_path)
                if vector_db:
                    self._docs_vector_cache[project] = vector_db
                return vector_db
        except Exception as e:
            print(f"❌ TIBCO ({project.upper()}): DOCS vector DB error: {e}")
        return None
    
    def _get_project_excel_vector_db(self, project):
        """Get EXCEL vector database"""
        if not hasattr(self, '_excel_vector_cache'):
            self._excel_vector_cache = {}
        
        if project in self._excel_vector_cache:
            return self._excel_vector_cache[project]
        
        project_config = self._get_project_config(project)
        excel_path = project_config['EXCEL_PATH']
        vector_path = f"tibco_{project}_excel_db"
        
        try:
            if os.path.exists(vector_path):
                vector_db = Chroma(persist_directory=vector_path, embedding_function=self.embeddings)
                self._excel_vector_cache[project] = vector_db
                return vector_db
            elif os.path.exists(excel_path):
                vector_db = self._build_excel_vector_db(excel_path, vector_path)
                if vector_db:
                    self._excel_vector_cache[project] = vector_db
                return vector_db
        except Exception as e:
            print(f"❌ TIBCO ({project.upper()}): EXCEL vector DB error: {e}")
        return None
    
    def _get_project_pdf_vector_db(self, project):
        """Get VECTOR_DB_SOURCE_PDF vector database"""
        if not hasattr(self, '_pdf_vector_cache'):
            self._pdf_vector_cache = {}
        
        if project in self._pdf_vector_cache:
            return self._pdf_vector_cache[project]
        
        project_config = self._get_project_config(project)
        pdf_path = project_config['VECTOR_DB_SOURCE_PDF']
        vector_path = f"tibco_{project}_pdf_db"
        
        try:
            if os.path.exists(vector_path):
                vector_db = Chroma(persist_directory=vector_path, embedding_function=self.embeddings)
                self._pdf_vector_cache[project] = vector_db
                return vector_db
            elif os.path.exists(pdf_path):
                vector_db = self._build_pdf_vector_db(pdf_path, vector_path)
                if vector_db:
                    self._pdf_vector_cache[project] = vector_db
                return vector_db
        except Exception as e:
            print(f"❌ TIBCO ({project.upper()}): PDF vector DB error: {e}")
        return None
    
    def _build_docs_vector_db(self, docs_dir, vector_path):
        """Build vector database for DOCS_DIRECTORY"""
        documents = []
        for root, _, files in os.walk(docs_dir):
            for file in files:
                if file.lower().endswith(('.pdf', '.docx')):
                    file_path = os.path.join(root, file)
                    chunks = self._load_and_process_document(file_path)
                    if chunks:
                        documents.extend(chunks)
        
        if documents:
            vector_db = Chroma.from_texts(
                texts=documents,
                embedding=self.embeddings,
                persist_directory=vector_path,
                metadatas=[{"source": "docs_directory"}] * len(documents)
            )
            vector_db.persist()
            return vector_db
        return None
    
    def _build_excel_vector_db(self, excel_path, vector_path):
        """Build vector database for EXCEL/JSON file"""
        try:
            documents = []
            
            if excel_path.endswith('.json'):
                # Handle JSON file
                with open(excel_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                if isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict):
                            content_parts = [f"{k}: {v}" for k, v in item.items() if v is not None]
                            if content_parts:
                                documents.append("\n".join(content_parts))
                elif isinstance(data, dict):
                    content_parts = [f"{k}: {v}" for k, v in data.items() if v is not None]
                    if content_parts:
                        documents.append("\n".join(content_parts))
            else:
                # Handle Excel file
                import pandas as pd
                df = pd.read_excel(excel_path)
                
                for idx, row in df.iterrows():
                    content_parts = []
                    for col in df.columns:
                        if pd.notnull(row[col]):
                            content_parts.append(f"{col}: {row[col]}")
                    
                    if content_parts:
                        documents.append("\n".join(content_parts))
            
            if documents:
                vector_db = Chroma.from_texts(
                    texts=documents,
                    embedding=self.embeddings,
                    persist_directory=vector_path,
                    metadatas=[{"source": "data_file"}] * len(documents)
                )
                vector_db.persist()
                return vector_db
        except Exception as e:
            print(f"❌ Error building data vector DB: {e}")
        return None
    
    def _build_pdf_vector_db(self, pdf_path, vector_path):
        """Build vector database for VECTOR_DB_SOURCE_PDF"""
        chunks = self._load_and_process_document(pdf_path)
        if chunks:
            vector_db = Chroma.from_texts(
                texts=chunks,
                embedding=self.embeddings,
                persist_directory=vector_path,
                metadatas=[{"source": "source_pdf"}] * len(chunks)
            )
            vector_db.persist()
            return vector_db
        return None
    
    def _query_project_excel(self, query, project):
        """Query project-specific Excel file"""
        project_config = self._get_project_config(project)
        excel_path = project_config['EXCEL_PATH']
        print(f"📊 TIBCO ({project.upper()}): Project EXCEL_PATH: {excel_path}")
        return query_excel(query, f'tibco_{project}')
    
    def _generate_clarification_questions(self, query):
        clarification_prompt = PromptTemplate(template="""Generate 3-4 clarification questions for: "{query}"

Previous conversation: {chat_history}

Format: 🤔 **Question**
• [Question 1]
• [Question 2]
• [Question 3]""")
        return LLMChain(llm=self.model, prompt=clarification_prompt).run(query=query, chat_history=self.memory.chat_memory.messages)
    
    def _test_vector_db(self):
        if self.persistent_vector_db:
            try:
                test_results = self.persistent_vector_db.similarity_search("test", k=1)
                print(f"Vector DB loaded with {len(test_results)} documents")
                if test_results:
                    print(f"Sample content: {test_results[0].page_content[:100]}...")
            except Exception as e:
                print(f"Vector DB test failed: {e}")
        else:
            print("No PDF vector DB to test")

    def ask(self, query, project='jsw'):
        print(f"🎯 TIBCO: Processing query for PROJECT: {project.upper()}")
        query_analysis = self._analyze_query(query)
        
        if query_analysis.get('is_greeting', False):
            greeting_response = GREETING_MESSAGE
            self.memory.save_context({"input": query}, {"output": greeting_response})
            return greeting_response
        
        if query_analysis.get('is_vague', False):
            return self._generate_clarification_questions(query)
        
        # LINEAR SEARCH APPROACH: Google Drive Search → Excel Vector DB → PDF Vector DB → LLM Fallback
        project_config = self._get_project_config(project)
        print(f"🔍 TIBCO ({project.upper()}): LINEAR SEARCH [1/4] Google Drive Search")
        
        # Step 1: Google Drive Search
        if self.use_google_drive:
            try:
                print(f"☁️ TIBCO ({project.upper()}): Searching Google Drive...")
                drive_results = google_drive_search(query, "TIBCO")
                if drive_results:
                    # Format the response from Google Drive search
                    response_parts = []
                    for result in drive_results:
                        response_parts.append(f"📄 **{result['name']}**\n🔗 {result['link']}\n\n{result['action_plan']}")
                    
                    if response_parts:
                        final_response = "\n\n---\n\n".join(response_parts)
                        final_response = self._format_response_with_source(final_response, 'google_drive')
                        print(f"✅ TIBCO ({project.upper()}): LINEAR SEARCH SUCCESS - Google Drive")
                        self.memory.save_context({"input": query}, {"output": final_response})
                        return final_response
                else:
                    print(f"❌ TIBCO ({project.upper()}): No relevant documents found in Google Drive")
            except Exception as e:
                print(f"❌ TIBCO ({project.upper()}): Google Drive search error: {e}")
        
        print(f"🔍 TIBCO ({project.upper()}): LINEAR SEARCH [2/4] File Operations Check")
        print(f"📁 TIBCO ({project.upper()}): Checking file accessibility:")
        if 'EXCEL_PATH' in project_config:
            file_type = "JSON" if project_config['EXCEL_PATH'].endswith('.json') else "EXCEL"
            print(f"   📊 {file_type}_PATH: {project_config['EXCEL_PATH']} - {'✅' if os.path.exists(project_config['EXCEL_PATH']) else '❌'}")
        
        # LINEAR SEARCH Step 3: JSON Data Search
        project_config = self._get_project_config(project)
        if 'EXCEL_PATH' in project_config and os.path.exists(project_config['EXCEL_PATH']):
            try:
                print(f"📊 TIBCO ({project.upper()}): LINEAR SEARCH [3/4] JSON Data Search")
                json_response = query_json_data(query, project_config['EXCEL_PATH'], "TIBCO")
                if json_response and "not found" not in json_response.lower():
                    json_response = self._format_response_with_source(json_response, 'json_data')
                    print(f"✅ TIBCO ({project.upper()}): LINEAR SEARCH SUCCESS - JSON Data")
                    self.memory.save_context({"input": query}, {"output": json_response})
                    return json_response
                else:
                    print(f"❌ TIBCO ({project.upper()}): No relevant JSON data found")
            except Exception as e:
                print(f"❌ TIBCO ({project.upper()}): JSON data search error: {e}")
        else:
            print(f"❌ TIBCO ({project.upper()}): JSON file not available")
        
        # LINEAR SEARCH Step 4: PDF Vector DB
        pdf_vector_db = self._get_project_pdf_vector_db(project)
        if pdf_vector_db:
            try:
                print(f"📋 TIBCO ({project.upper()}): LINEAR SEARCH [4/4] PDF Vector DB Search")
                relevant_docs = pdf_vector_db.similarity_search(query, k=2)
                if relevant_docs:
                    context = "\n\n".join([doc.page_content for doc in relevant_docs])
                    self._rate_limit()
                    response = self.qa_chain_with_context.run(context=context, question=query)
                    if response.strip() != "CONTEXT_NOT_RELEVANT":
                        response = self._format_response_with_source(response, 'pdf_vector')
                        print(f"✅ TIBCO ({project.upper()}): LINEAR SEARCH SUCCESS - PDF Vector DB")
                        self.memory.save_context({"input": query}, {"output": response})
                        return response
                    else:
                        print(f"❌ TIBCO ({project.upper()}): PDF Vector DB context not relevant")
                else:
                    print(f"❌ TIBCO ({project.upper()}): No matches in PDF Vector DB")
            except Exception as e:
                print(f"❌ TIBCO ({project.upper()}): PDF Vector DB error: {e}")
        else:
            print(f"❌ TIBCO ({project.upper()}): PDF Vector DB not available")
        
        # LINEAR SEARCH Step 5: LLM Fallback
        print(f"🤖 TIBCO ({project.upper()}): LINEAR SEARCH [5/5] LLM Fallback")
        self._rate_limit()
        general_response = self.general_qa_chain.run(
            question=query, 
            chat_history=self.memory.chat_memory.messages
        )
        general_response = self._format_response_with_source(general_response, 'llm_fallback')
        print(f"✅ TIBCO ({project.upper()}): LINEAR SEARCH SUCCESS - LLM Fallback")
        print(f"📝 TIBCO Response Preview: {general_response[:100]}...")
        self.memory.save_context({"input": query}, {"output": general_response})
        return general_response

# Flask Web Application
app = Flask(__name__)
CORS(app)
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0

tibco_agent = None

def initialize_agent():
    global tibco_agent
    if tibco_agent is None:
        tibco_agent = Intelligent_TIBCO_Agent()
        print(f"Agents initialized - TIBCO: ✓, Workato: {'✓' if tibco_agent.workato_agent else '✗'}, Spotfire: {'✓' if tibco_agent.spotfire_agent else '✗'}")

# Get project root directory (go up 3 levels from src/agents/tibco_agent.py)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

@app.route('/')
def index():
    template_path = os.path.join(PROJECT_ROOT, 'templates')
    return send_from_directory(template_path, 'index.html')

@app.route('/static/css/<path:filename>')
def serve_css(filename):
    return send_from_directory(os.path.join(PROJECT_ROOT, 'static', 'css'), filename)

@app.route('/static/js/<path:filename>')
def serve_js(filename):
    return send_from_directory(os.path.join(PROJECT_ROOT, 'static', 'js'), filename)

@app.route('/documents/<path:filename>')
def serve_document(filename):
    return send_from_directory(tibco_agent.docs_path, filename)

@app.route('/show/support_doc.pdf')
def show_support_doc():
    if tibco_agent and tibco_agent.pdf_available:
        return send_from_directory(os.path.dirname(tibco_agent.vector_db_pdf), 'support_doc.pdf')
    else:
        return jsonify({'error': 'Support document not available'}), 404

@app.route('/view/<path:filename>')
def view_document(filename):
    return f'''
    <!DOCTYPE html>
    <html>
    <head><title>{filename}</title></head>
    <body style="margin:0;">
        <iframe src="/documents/{filename}" width="100%" height="100vh" frameborder="0"></iframe>
    </body>
    </html>
    '''

@app.route('/embed/<path:filename>')
def embed_document(filename):
    try:
        file_path = os.path.join(tibco_agent.docs_path, filename)
        if not os.path.exists(file_path):
            return jsonify({'error': 'File not found'}), 404
        
        content = ""
        images = []
        
        if filename.lower().endswith('.pdf'):
            pdf_reader = PdfReader(file_path)
            content = "\n".join([page.extract_text() or "" for page in pdf_reader.pages])
            
            if fitz:
                pdf_doc = fitz.open(file_path)
                for page_num in range(len(pdf_doc)):
                    page = pdf_doc.load_page(page_num)
                    image_list = page.get_images()
                    for img_index, img in enumerate(image_list):
                        try:
                            xref = img[0]
                            pix = fitz.Pixmap(pdf_doc, xref)
                            if pix.n - pix.alpha < 4:
                                img_data = pix.tobytes("png")
                                img_base64 = base64.b64encode(img_data).decode()
                                images.append({
                                    'page': page_num + 1,
                                    'index': img_index,
                                    'data': f'data:image/png;base64,{img_base64}'
                                })
                            pix = None
                        except Exception:
                            continue
                pdf_doc.close()
                        
        elif filename.lower().endswith('.docx'):
            doc = docx.Document(file_path)
            content = "\n".join([para.text for para in doc.paragraphs])
            
            try:
                for rel in doc.part.rels.values():
                    if hasattr(rel, 'target_ref') and "image" in rel.target_ref:
                        try:
                            img_data = rel.target_part.blob
                            img_base64 = base64.b64encode(img_data).decode()
                            content_type = getattr(rel.target_part, 'content_type', 'image/png')
                            if 'png' in content_type:
                                img_format = 'png'
                            elif 'jpeg' in content_type or 'jpg' in content_type:
                                img_format = 'jpeg'
                            else:
                                img_format = 'png'
                            
                            images.append({
                                'name': rel.target_ref.split('/')[-1],
                                'data': f'data:image/{img_format};base64,{img_base64}'
                            })
                        except Exception:
                            continue
            except Exception:
                pass
        
        return jsonify({
            'filename': filename,
            'content': content,
            'images': images,
            'type': 'document_embed'
        })
    except Exception as e:
        return jsonify({
            'error': f'Error reading document: {str(e)}',
            'filename': filename,
            'content': '',
            'images': [],
            'type': 'document_embed'
        }), 500

@app.route('/show/<path:filename>')
def show_document_with_images(filename):
    try:
        file_path = os.path.join(tibco_agent.docs_path, filename)
        if not os.path.exists(file_path):
            return jsonify({'error': 'File not found'}), 404
        
        content_parts = []
        
        if filename.lower().endswith('.docx'):
            doc = docx.Document(file_path)
            
            images = {}
            try:
                for rel in doc.part.rels.values():
                    if hasattr(rel, 'target_ref') and "image" in rel.target_ref:
                        try:
                            img_data = rel.target_part.blob
                            img_base64 = base64.b64encode(img_data).decode()
                            content_type = getattr(rel.target_part, 'content_type', 'image/png')
                            if 'png' in content_type:
                                img_format = 'png'
                            elif 'jpeg' in content_type or 'jpg' in content_type:
                                img_format = 'jpeg'
                            else:
                                img_format = 'png'
                            
                            img_name = rel.target_ref.split('/')[-1]
                            images[img_name] = {
                                'data': f'data:image/{img_format};base64,{img_base64}',
                                'format': img_format
                            }
                        except Exception:
                            continue
            except Exception:
                pass
            
            for para in doc.paragraphs:
                if para.text.strip():
                    content_parts.append({
                        'type': 'text',
                        'content': para.text
                    })
            
            for img_name, img_info in images.items():
                content_parts.append({
                    'type': 'image',
                    'data': img_info['data'],
                    'name': img_name
                })
                        
        elif filename.lower().endswith('.pdf'):
            if fitz:
                pdf_doc = fitz.open(file_path)
                for page_num in range(len(pdf_doc)):
                    page = pdf_doc.load_page(page_num)
                    
                    content_parts.append({
                        'type': 'page_header',
                        'content': f'Page {page_num + 1}'
                    })
                    
                    text = page.get_text()
                    if text.strip():
                        content_parts.append({
                            'type': 'text',
                            'content': text
                        })
                    
                    image_list = page.get_images()
                    for img_index, img in enumerate(image_list):
                        try:
                            xref = img[0]
                            pix = fitz.Pixmap(pdf_doc, xref)
                            if pix.n - pix.alpha < 4:
                                img_data = pix.tobytes("png")
                                img_base64 = base64.b64encode(img_data).decode()
                                content_parts.append({
                                    'type': 'image',
                                    'data': f'data:image/png;base64,{img_base64}',
                                    'page': page_num + 1,
                                    'index': img_index
                                })
                            pix = None
                        except Exception:
                            continue
                            
                pdf_doc.close()
        
        return jsonify({
            'filename': filename,
            'content_parts': content_parts,
            'type': 'document_display'
        })
        
    except Exception as e:
        return jsonify({'error': f'Error: {str(e)}'}), 500

@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        data = request.get_json()
        user_query = data.get('query', '')
        selected_tool = data.get('tool', 'tibco')
        
        if not user_query:
            return jsonify({'error': 'No query provided'}), 400
        
        if tibco_agent is None:
            return jsonify({'response': 'Support agent is not available. Please try again later.'}), 500
        
        # Handle different tools
        if selected_tool == 'workato':
            # Handle Workato queries with dedicated agent
            if tibco_agent.workato_agent:
                try:
                    print(f"🔗 CHAT: Routing query to Workato agent: {user_query[:50]}...")
                    workato_response = tibco_agent.workato_agent.ask(user_query)
                    response = f"🔗 **Workato Integration:**\n\n{workato_response}"
                except Exception as e:
                    print(f"❌ CHAT: Workato agent error: {e}")
                    response = tibco_agent.ask(user_query)
            else:
                response = f"🔗 **Workato Integration:**\n\nWorkato agent not available. Using general TIBCO assistance.\n\n{tibco_agent.ask(user_query)}"
        elif selected_tool == 'spotfire':
            # Handle Tibco Spotfire queries with dedicated agent
            if tibco_agent.spotfire_agent:
                try:
                    print(f"📊 CHAT: Routing query to Spotfire agent: {user_query[:50]}...")
                    spotfire_response = tibco_agent.spotfire_agent.ask(user_query)
                    response = f"📊 **Tibco Spotfire Analysis:**\n\n{spotfire_response}"
                except Exception as e:
                    print(f"❌ CHAT: Spotfire agent error: {e}")
                    response = tibco_agent.ask(user_query)
            else:
                response = f"📊 **Tibco Spotfire:**\n\nSpotfire agent not available. Using general TIBCO assistance.\n\n{tibco_agent.ask(user_query)}"
        else:  # Default to TIBCO
            print(f"🔧 CHAT: Routing query to TIBCO agent: {user_query[:50]}...")
            project = data.get('project', 'jsw')
            response = tibco_agent.ask(user_query, project)
        
        return jsonify({'response': response})
        
    except Exception as e:
        print(f"Error in chat endpoint: {e}")
        return jsonify({'response': 'Sorry, I encountered an error. Please try again.'}), 500

if __name__ == "__main__":
    try:
        from config.tibco_config import HOST, PORT, DEBUG
        tibco_agent = Intelligent_TIBCO_Agent()
        
        print("L1 Support Bot initialized successfully!")
        print(f"Available agents: TIBCO ✓, Workato {'✓' if tibco_agent.workato_agent else '✗'}, Spotfire {'✓' if tibco_agent.spotfire_agent else '✗'}")
        print("Starting Flask web server...")
        print(f"Open your browser and go to: http://{HOST}:{PORT}")
        app.run(debug=DEBUG, host=HOST, port=PORT)

    except Exception as e:
        print(f"Error: {e}")
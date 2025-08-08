import os
import pathlib
import warnings
import logging
import base64
import docx
from PyPDF2 import PdfReader
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

from langchain_google_genai import GoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_community.vectorstores import Chroma, FAISS
from langchain.text_splitter import CharacterTextSplitter
from langchain_core.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain.memory import ConversationBufferMemory
from config.workato_config import (
    GOOGLE_API_KEY, DOCS_DIRECTORY, VECTOR_DB_SOURCE_PDF, EXCEL_PATH,
    MODEL_NAME, TEMPERATURE, MAX_OUTPUT_TOKENS, EMBEDDINGS_MODEL, GREETING_MESSAGE,
    AGENT_NAME, HOST, PORT, DEBUG
)
from src.utils.google_drive_search import handle_user_query as google_drive_search
from src.utils.json_analysis import query_json_data

try:
    import fitz  # PyMuPDF for PDF image extraction
except ImportError:
    fitz = None

warnings.filterwarnings("ignore")
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "3"
logging.getLogger().setLevel(logging.ERROR)

class Intelligent_WORKATO_Agent:
    def __init__(self):
        if not GOOGLE_API_KEY:
            raise ValueError("Google API key cannot be empty.")
        
        # Check if using Google Drive or local files
        self.use_google_drive = True  # Workato now uses Google Drive
        if DOCS_DIRECTORY and not os.path.isdir(DOCS_DIRECTORY):
            print(f"Warning: Local docs folder not found: {DOCS_DIRECTORY}. Using Google Drive.")

        self.docs_path = DOCS_DIRECTORY
        self.vector_db_pdf = VECTOR_DB_SOURCE_PDF
        self.pdf_available = VECTOR_DB_SOURCE_PDF and os.path.isfile(VECTOR_DB_SOURCE_PDF)
        
        if self.pdf_available:
            self.vector_db_path = os.path.join(os.path.dirname(VECTOR_DB_SOURCE_PDF), "workato_doc_db")
        else:
            self.vector_db_path = None
            print("PDF not available, skipping PDF vector DB initialization")

        self.file_list = self._scan_for_files()
        self.model = GoogleGenerativeAI(model=MODEL_NAME, google_api_key=GOOGLE_API_KEY, temperature=TEMPERATURE, max_output_tokens=MAX_OUTPUT_TOKENS)
        self.embeddings = GoogleGenerativeAIEmbeddings(model=EMBEDDINGS_MODEL, google_api_key=GOOGLE_API_KEY)

        # Initialize PDF vector DB only if PDF is available
        if self.pdf_available:
            if not os.path.exists(self.vector_db_path) or not os.listdir(self.vector_db_path):
                print("Building vector DB from workato support PDF...")
                self._build_vector_db_from_pdf()
            self.persistent_vector_db = Chroma(persist_directory=self.vector_db_path, embedding_function=self.embeddings)
        else:
            self.persistent_vector_db = None

        self.memory = ConversationBufferMemory(memory_key="chat_history", return_messages=True)
        self.qa_chain_with_context = self._setup_qa_chain_with_context()
        self.general_qa_chain = self._setup_general_qa_chain()
        
        # Test vector DB
        self._test_vector_db()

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
            raise RuntimeError("No text extracted from the workato support PDF.")

        Chroma.from_texts(
            texts=chunks,
            embedding=self.embeddings,
            persist_directory=self.vector_db_path,
            metadatas=[{"source": os.path.basename(self.vector_db_pdf)}] * len(chunks),
        ).persist()

    def _setup_qa_chain_with_context(self):
        prompt = PromptTemplate(template="""You are a WORKATO integration expert.

**CRITICAL RULES:**
1. If the context does NOT directly address the user's question, respond EXACTLY: "CONTEXT_NOT_RELEVANT"
2. ONLY extract information that exists in the provided context
3. Do NOT add any external knowledge or assumptions
4. Be specific and technical for Workato integrations

**Context from documentation:**
{context}

**User Question:** {question}

**Instructions:**
If the context contains relevant information, provide:

**Integration Analysis**
[What the integration issue is based on context]

**Solution Steps**
1. [First step from context]
2. [Second step from context]
3. [Continue with all steps mentioned]

**Technical Details**
- Connectors: [specific connectors from context]
- Recipes: [recipe configurations from context]
- APIs: [API endpoints from context]

**Additional Notes**
[Any warnings or important points from context]

**Remember:** Extract ONLY what's written in the context. If context doesn't match the question, respond "CONTEXT_NOT_RELEVANT".

Response:""")
        return LLMChain(llm=self.model, prompt=prompt)

    def _setup_general_qa_chain(self):
        prompt = PromptTemplate(template="""You are an intelligent WORKATO assistant.
        For general queries during conversation (like greetings, thanks, casual questions), provide friendly, contextual responses.
        Consider the conversation history to maintain context. Adjust your response depth and style based on the user's question complexity and needs.
For technical queries, provide clear, actionable guidance with:
- Integration assessment
- Step-by-step solutions
- Connector recommendations
- Best practices for Workato

If user asks for summary, provide concise response in 2-3 lines based on previous conversation context.

Previous conversation: {chat_history}
User question: {question}

Response:""")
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
    
    def _generate_clarification_questions(self, query):
        clarification_prompt = PromptTemplate(template="""Generate 3-4 clarification questions for: "{query}"

Previous conversation: {chat_history}

Format: 🔗 **Question**
• [Question 1]
• [Question 2]
• [Question 3]""")
        return LLMChain(llm=self.model, prompt=clarification_prompt).run(query=query, chat_history=self.memory.chat_memory.messages)
    
    def _test_vector_db(self):
        if self.persistent_vector_db:
            try:
                test_results = self.persistent_vector_db.similarity_search("test", k=1)
                print(f"Workato Vector DB loaded with {len(test_results)} documents")
                if test_results:
                    print(f"Sample content: {test_results[0].page_content[:100]}...")
            except Exception as e:
                print(f"Workato Vector DB test failed: {e}")
        else:
            print("No Workato PDF vector DB to test")

    def ask(self, query):
        query_analysis = self._analyze_query(query)
        
        if query_analysis.get('is_greeting', False):
            greeting_response = GREETING_MESSAGE
            self.memory.save_context({"input": query}, {"output": greeting_response})
            return greeting_response
        
        if query_analysis.get('is_vague', False):
            return self._generate_clarification_questions(query)
        
        # LINEAR SEARCH APPROACH: Google Drive Search → Excel Vector DB → PDF Vector DB → LLM Fallback
        print(f"🔍 WORKATO: LINEAR SEARCH [1/5] Google Drive Search")
        
        # Step 1: Google Drive Search
        if self.use_google_drive:
            try:
                print(f"☁️ WORKATO: Searching Google Drive...")
                drive_results = google_drive_search(query, "WORKATO")
                if drive_results:
                    # Format the response from Google Drive search
                    response_parts = []
                    for result in drive_results:
                        response_parts.append(f"📄 **{result['name']}**\n🔗 {result['link']}\n\n{result['action_plan']}")
                    
                    if response_parts:
                        final_response = "\n\n---\n\n".join(response_parts)
                        print(f"✅ WORKATO: LINEAR SEARCH SUCCESS - Google Drive")
                        self.memory.save_context({"input": query}, {"output": final_response})
                        return final_response
                else:
                    print(f"❌ WORKATO: No relevant documents found in Google Drive")
            except Exception as e:
                print(f"❌ WORKATO: Google Drive search error: {e}")
        
        print(f"🔍 WORKATO: LINEAR SEARCH [2/5] File Operations Check")
        print(f"📁 WORKATO: Checking file accessibility:")
        print(f"   📊 EXCEL_PATH: {EXCEL_PATH} - {'✅' if os.path.exists(EXCEL_PATH) else '❌'}")
        print(f"   📋 VECTOR_DB_SOURCE_PDF: {VECTOR_DB_SOURCE_PDF} - {'✅' if os.path.exists(VECTOR_DB_SOURCE_PDF) else '❌'}")
        
        # LINEAR SEARCH Step 3: JSON Data Search
        if os.path.exists(EXCEL_PATH):
            try:
                print(f"📊 WORKATO: LINEAR SEARCH [3/5] JSON Data Search")
                json_response = query_json_data(query, EXCEL_PATH, "WORKATO")
                if json_response and "not found" not in json_response.lower():
                    print(f"✅ WORKATO: LINEAR SEARCH SUCCESS - JSON Data")
                    self.memory.save_context({"input": query}, {"output": json_response})
                    return json_response
                else:
                    print(f"❌ WORKATO: No relevant JSON data found")
            except Exception as e:
                print(f"❌ WORKATO: JSON data search error: {e}")
        else:
            print(f"❌ WORKATO: JSON file not found")
        
        # LINEAR SEARCH Step 4: PDF Vector DB
        if self.persistent_vector_db:
            try:
                print(f"📋 WORKATO: LINEAR SEARCH [4/5] PDF Vector DB Search")
                relevant_docs = self.persistent_vector_db.similarity_search(query, k=2)
                if relevant_docs:
                    context = "\n\n".join([doc.page_content for doc in relevant_docs])
                    response = self.qa_chain_with_context.run(context=context, question=query)
                    if response.strip() != "CONTEXT_NOT_RELEVANT":
                        print(f"✅ WORKATO: LINEAR SEARCH SUCCESS - PDF Vector DB")
                        self.memory.save_context({"input": query}, {"output": response})
                        return response
                    else:
                        print(f"❌ WORKATO: PDF Vector DB context not relevant")
                else:
                    print(f"❌ WORKATO: No matches in PDF Vector DB")
            except Exception as e:
                print(f"❌ WORKATO: PDF Vector DB error: {e}")
        else:
            print(f"❌ WORKATO: PDF Vector DB not available")
        
        # LINEAR SEARCH Step 5: LLM Fallback
        print(f"🤖 WORKATO: LINEAR SEARCH [5/5] LLM Fallback")
        general_response = self.general_qa_chain.run(
            question=query, 
            chat_history=self.memory.chat_memory.messages
        )
        print(f"✅ WORKATO: LINEAR SEARCH SUCCESS - LLM Fallback")
        self.memory.save_context({"input": query}, {"output": general_response})
        return general_response
    
    def _build_excel_vector_db(self, excel_path, vector_path):
        """Build vector database from Excel file"""
        try:
            import pandas as pd
            df = pd.read_excel(excel_path)
            documents = []
            
            for idx, row in df.iterrows():
                content_parts = []
                for col in df.columns:
                    if pd.notnull(row[col]):
                        content_parts.append(f"{col}: {row[col]}")
                
                if content_parts:
                    content = "\n".join(content_parts)
                    documents.append(content)
            
            if documents:
                vector_db = Chroma.from_texts(
                    texts=documents,
                    embedding=self.embeddings,
                    persist_directory=vector_path,
                    metadatas=[{"source": "excel_file"}] * len(documents)
                )
                vector_db.persist()
                return vector_db
        except Exception as e:
            print(f"❌ Error building Excel vector DB: {e}")
        return None
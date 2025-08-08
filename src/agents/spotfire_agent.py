import os
import json
import pandas as pd
from langchain_google_genai import GoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain.memory import ConversationBufferMemory
import google.generativeai as genai
from PIL import Image
import io
from config.spotfire_config import (
    GOOGLE_API_KEY, MODEL_NAME, TEMPERATURE, MAX_OUTPUT_TOKENS,
    EXCEL_KB_PATH, AGENT_NAME, GREETING_MESSAGE
)
from src.utils.google_drive_search import handle_user_query as google_drive_search
from src.utils.json_analysis import query_json_data

class SpotfireAgent:
    def __init__(self):
        self.model = GoogleGenerativeAI(
            model=MODEL_NAME, 
            google_api_key=GOOGLE_API_KEY, 
            temperature=TEMPERATURE,
            max_output_tokens=MAX_OUTPUT_TOKENS
        )
        self.memory = ConversationBufferMemory(memory_key="chat_history", return_messages=True)
        
        # Load Excel knowledge base
        self.excel_kb_path = EXCEL_KB_PATH
        self.excel_knowledge = self._load_excel_knowledge()
        print(f"Spotfire Excel loaded: {not self.excel_knowledge.empty}, Rows: {len(self.excel_knowledge) if not self.excel_knowledge.empty else 0}")
        
        self.qa_chain = self._setup_qa_chain()
        self.gemini_chain = self._setup_gemini_chain()
    
    def _load_excel_knowledge(self):
        """Load knowledge base from Excel file"""
        try:
            if os.path.exists(self.excel_kb_path):
                df = pd.read_excel(self.excel_kb_path)
                print(f"Loaded {len(df)} Spotfire issues from Excel knowledge base")
                return df
            else:
                print(f"Excel knowledge base not found at {self.excel_kb_path}")
                return pd.DataFrame()
        except Exception as e:
            print(f"Error loading Excel knowledge base: {e}")
            return pd.DataFrame()
    
    def _setup_qa_chain(self):
        prompt = PromptTemplate(template="""You are a friendly, enthusiastic Spotfire expert who loves helping with data visualization! 📈

**YOUR PERSONALITY:**
- Be warm, conversational, and genuinely excited about Spotfire
- Handle casual questions and technical queries naturally
- Match the user's communication style
- Show enthusiasm for solving visualization challenges

**CRITICAL RULES:**
1. If knowledge base doesn't address the question, respond: "CONTEXT_NOT_RELEVANT"
2. DEEPLY ANALYZE all Excel data content and create comprehensive, logical steps
3. Synthesize information from multiple sources if available
4. Be naturally conversational and precise
5. NO hallucination - only use provided data
6. IMPORTANT: Intelligently detect if the user's question is a follow-up to the previous response or a completely new unrelated question. If it's a follow-up seeking clarification, elaboration, or building on the previous answer, use Gemini conversational response. If it's a new independent question about a different topic, search knowledge base first
7. For follow-up questions, reference previous discussion naturally

**Excel Knowledge Base Data:**
{knowledge_context}

**User Question:** {question}

**ANALYZE ALL DATA and provide this friendly, comprehensive structure:**

📈 **Let's Solve This Spotfire Challenge!**
[Warm analysis of the Excel data with friendly explanation of the complete solution]

📋 **Here's Your Complete Solution Path**
**Step 1:** [First detailed action based on thorough data analysis]
**Step 2:** [Next comprehensive step from data analysis]
**Step 3:** [Continue with all organized, detailed steps]
**Step 4:** [Additional thorough steps as needed]
**Step 5:** [Final verification/testing steps]

⚙️ **Technical Implementation Details**
• **Configuration:** [all settings from data]
• **Code/Scripts:** `[complete code from data]`
• **Visualizations:** [all chart types/methods from data]
• **Data Sources:** [connection details from data]
• **Additional Setup:** [other technical details from data]

🔍 **What's Really Happening Here**
[Friendly analysis of what caused the issue based on data]

⚠️ **Important Things to Remember**
[All key warnings and considerations from data]

**Be naturally conversational, thoroughly analyze everything, and provide complete solutions based on the Excel knowledge base!**

Response:""")
        return LLMChain(llm=self.model, prompt=prompt)
    
    def _setup_gemini_chain(self):
        prompt = PromptTemplate(template="""You are a friendly, conversational Spotfire expert who loves helping with data visualization! 📈

**YOUR APPROACH:**
- Be warm and naturally conversational
- Reference previous discussion smoothly when relevant
- Build comprehensively on what was discussed
- Show enthusiasm for helping with Spotfire

**Previous conversation:** {chat_history}
**User question:** {question}

**Instructions:**
- Build naturally on the previous response if it's a follow-up
- Be conversational and genuinely helpful
- Provide comprehensive, detailed Spotfire steps
- Reference previous discussion in a natural way
- Expand with additional Spotfire insights when helpful

**Response Format:**
📈 **Spotfire Solution**
[Natural, conversational response that matches the question type]

📋 **Step-by-Step Guide**
**Step 1:** [Clear, detailed Spotfire action]
**Step 2:** [Next comprehensive step]
**Step 3:** [Continue with thorough steps]
**Step 4:** [Additional detailed steps as needed]
**Step 5:** [Final verification steps]

⚙️ **Spotfire Technical Details**
• **Features:** [relevant Spotfire features]
• **Configuration:** [specific settings]
• **Visualizations:** [chart types and methods]
• **Data Connections:** [connection details]

📚 **Additional Spotfire Tips**
[Helpful suggestions and best practices]

**Be naturally conversational, comprehensive, and build meaningfully on our previous Spotfire discussion!**

Response:""")
        return LLMChain(llm=self.model, prompt=prompt)
    
    def _get_relevant_knowledge(self, query):
        """Fast search Excel knowledge base (EXCEL_PATH)"""
        if self.excel_knowledge.empty:
            return "No knowledge base available."
        
        query_words = [word.lower() for word in query.split() if len(word) > 1]
        if not query_words:
            return "EXCEL_NOT_RELEVANT"
        
        # Fast vectorized search using pandas
        try:
            # Convert all data to string and search
            text_data = self.excel_knowledge.astype(str).apply(lambda x: ' '.join(x).lower(), axis=1)
            
            # Find rows containing any query word
            matches = text_data[text_data.str.contains('|'.join(query_words), na=False, regex=False)]
            
            if not matches.empty:
                # Get first 2 matching rows for speed
                relevant_rows = self.excel_knowledge.loc[matches.head(2).index]
                result = str(relevant_rows.to_dict('records'))
                return result
        except Exception as e:
            print(f"❌ SPOTFIRE: EXCEL_PATH search failed: {e}")
        
        return "EXCEL_NOT_RELEVANT"
    
    def _is_followup_question(self, query):
        """AI-based dynamic follow-up detection"""
        if len(self.memory.chat_memory.messages) < 2:
            return False
        
        last_response = str(self.memory.chat_memory.messages[-1])
        
        # Use AI to determine if this is a follow-up question
        followup_prompt = f"Previous: {last_response[:100]}\nCurrent: {query[:50]}\nType: FOLLOWUP/NEW"
        
        try:
            followup_check = self.model.invoke(followup_prompt).strip()
            return "FOLLOWUP" in followup_check.upper()
        except Exception as e:
            print(f"Follow-up detection failed: {e}")
            return False
    
    def _is_casual_question(self, query):
        """AI-based casual question detection"""
        casual_prompt = f"Question: {query[:50]}\nType: CASUAL/TECHNICAL"
        
        try:
            casual_check = self.model.invoke(casual_prompt).strip()
            return "CASUAL" in casual_check.upper()
        except Exception as e:
            print(f"Casual detection failed: {e}")
            return len(query.split()) <= 3  # Fallback: short questions likely casual
    
    def ask(self, query):
        """Process user query following linear search sequence"""
        print(f"Spotfire Agent processing: {query}")
        
        # LINEAR SEARCH APPROACH: Google Drive Search → Excel Vector DB → PDF Vector DB → LLM Fallback
        print(f"🔍 SPOTFIRE: LINEAR SEARCH [1/5] Google Drive Search")
        
        # Step 1: Google Drive Search
        try:
            print(f"☁️ SPOTFIRE: Searching Google Drive...")
            drive_results = google_drive_search(query, "SPOTFIRE")
            if drive_results:
                # Format the response from Google Drive search
                response_parts = []
                for result in drive_results:
                    response_parts.append(f"📄 **{result['name']}**\n🔗 {result['link']}\n\n{result['action_plan']}")
                
                if response_parts:
                    final_response = "\n\n---\n\n".join(response_parts)
                    print(f"✅ SPOTFIRE: LINEAR SEARCH SUCCESS - Google Drive")
                    self.memory.save_context({"input": query}, {"output": final_response})
                    return final_response
            else:
                print(f"❌ SPOTFIRE: No relevant documents found in Google Drive")
        except Exception as e:
            print(f"❌ SPOTFIRE: Google Drive search error: {e}")
        
        print(f"🔍 SPOTFIRE: LINEAR SEARCH [2/5] File Operations Check")
        print(f"📁 SPOTFIRE: Checking file accessibility:")
        print(f"   📊 EXCEL_KB_PATH: {EXCEL_KB_PATH} - {'✅' if os.path.exists(EXCEL_KB_PATH) else '❌'}")
        
        # LINEAR SEARCH Step 3: JSON Data Search
        try:
            print(f"📊 SPOTFIRE: LINEAR SEARCH [3/5] JSON Data Search")
            if os.path.exists(EXCEL_KB_PATH):
                json_response = query_json_data(query, EXCEL_KB_PATH, "SPOTFIRE")
                if json_response and "not found" not in json_response.lower():
                    print(f"✅ SPOTFIRE: LINEAR SEARCH SUCCESS - JSON Data")
                    self.memory.save_context({"input": query}, {"output": json_response})
                    return json_response
                else:
                    print(f"❌ SPOTFIRE: No relevant JSON data found")
            else:
                print(f"❌ SPOTFIRE: JSON file not available")
        except Exception as e:
            print(f"❌ SPOTFIRE: JSON data search error: {e}")
        
        # LINEAR SEARCH Step 4: PDF Vector DB (create if needed)
        pdf_vector_db = None
        pdf_vector_path = "spotfire_pdf_db"
        try:
            print(f"📋 SPOTFIRE: LINEAR SEARCH [4/5] PDF Vector DB Search")
            # Check if we have any PDF files to process
            pdf_files = []
            if hasattr(self, 'docs_path') and os.path.exists(self.docs_path):
                for root, _, files in os.walk(self.docs_path):
                    for file in files:
                        if file.lower().endswith('.pdf'):
                            pdf_files.append(os.path.join(root, file))
            
            if pdf_files:
                if os.path.exists(pdf_vector_path):
                    from langchain_community.vectorstores import Chroma
                    from langchain_google_genai import GoogleGenerativeAIEmbeddings
                    embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001", google_api_key=GOOGLE_API_KEY)
                    pdf_vector_db = Chroma(persist_directory=pdf_vector_path, embedding_function=embeddings)
                else:
                    pdf_vector_db = self._build_pdf_vector_db(pdf_files, pdf_vector_path)
                
                if pdf_vector_db:
                    relevant_docs = pdf_vector_db.similarity_search(query, k=2)
                    if relevant_docs:
                        context = "\n\n".join([doc.page_content for doc in relevant_docs])
                        response = self._generate_contextual_response(query, context, "PDF Documentation")
                        if response and not response.strip().startswith("CONTEXT_NOT_RELEVANT"):
                            print(f"✅ SPOTFIRE: LINEAR SEARCH SUCCESS - PDF Vector DB")
                            self.memory.save_context({"input": query}, {"output": response})
                            return response
                        else:
                            print(f"❌ SPOTFIRE: PDF Vector DB context not relevant")
                    else:
                        print(f"❌ SPOTFIRE: No matches in PDF Vector DB")
            else:
                print(f"❌ SPOTFIRE: No PDF files found")
        except Exception as e:
            print(f"❌ SPOTFIRE: PDF Vector DB error: {e}")
        
        # LINEAR SEARCH Step 5: LLM Fallback
        print(f"🤖 SPOTFIRE: LINEAR SEARCH [5/5] LLM Fallback")
        try:
            gemini_response = self.gemini_chain.run({
                "question": query,
                "chat_history": ""
            })
            print(f"✅ SPOTFIRE: LINEAR SEARCH SUCCESS - LLM Fallback")
            self.memory.save_context({"input": query}, {"output": gemini_response})
            return gemini_response
            
        except Exception as e:
            print(f"❌ SPOTFIRE: LLM Fallback error: {e}")
            return "Sorry, I encountered an issue. Could you please rephrase your question?"
    
    def _build_pdf_vector_db(self, pdf_files, vector_path):
        """Build vector database from PDF files"""
        try:
            from PyPDF2 import PdfReader
            from langchain.text_splitter import CharacterTextSplitter
            from langchain_community.vectorstores import Chroma
            from langchain_google_genai import GoogleGenerativeAIEmbeddings
            
            embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001", google_api_key=GOOGLE_API_KEY)
            all_chunks = []
            
            for pdf_file in pdf_files:
                try:
                    pdf_reader = PdfReader(pdf_file)
                    text = "".join(page.extract_text() or "" for page in pdf_reader.pages)
                    
                    if text.strip():
                        splitter = CharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
                        chunks = splitter.split_text(text)
                        all_chunks.extend(chunks)
                except Exception as e:
                    print(f"❌ Error processing PDF {pdf_file}: {e}")
            
            if all_chunks:
                vector_db = Chroma.from_texts(
                    texts=all_chunks,
                    embedding=embeddings,
                    persist_directory=vector_path,
                    metadatas=[{"source": "pdf_files"}] * len(all_chunks)
                )
                vector_db.persist()
                return vector_db
        except Exception as e:
            print(f"❌ Error building PDF vector DB: {e}")
        return None
    
    def _generate_contextual_response(self, query, context, source_type):
        """Generate response using context from vector DB"""
        try:
            prompt = PromptTemplate(
                template="""You are a Spotfire expert. Use the provided context to answer the user's question.

**CRITICAL RULES:**
1. If the context does NOT directly address the user's question, respond EXACTLY: "CONTEXT_NOT_RELEVANT"
2. ONLY extract information that exists in the provided context
3. Do NOT add any external knowledge or assumptions

**Context from {source_type}:**
{context}

**User Question:** {question}

**Response:**""",
                input_variables=["context", "question", "source_type"]
            )
            
            chain = LLMChain(llm=self.model, prompt=prompt)
            response = chain.run(context=context, question=query, source_type=source_type)
            
            return response.strip()
            
        except Exception as e:
            print(f"❌ Error generating contextual response: {e}")
            return None
    
    def analyze_image(self, image_data):
        """OCR analysis for Spotfire images"""
        try:
            image = Image.open(io.BytesIO(image_data))
            genai.configure(api_key=GOOGLE_API_KEY)
            model = genai.GenerativeModel(MODEL_NAME)
            
            ocr_response = model.generate_content(["Extract all text from this image. Be precise and maintain formatting.", image])
            extracted_text = ocr_response.text
            
            analysis_prompt = f"""Analyze this Spotfire error and provide solution:

{extracted_text}

Provide Spotfire-specific:
1. Error type and component
2. Root cause in Spotfire context
3. Step-by-step Spotfire solution
4. Spotfire best practices"""
            
            analysis_response = model.generate_content(analysis_prompt)
            return extracted_text, analysis_response.text
            
        except Exception as e:
            if "429" in str(e) or "quota" in str(e).lower():
                return "API quota exceeded", "**Spotfire Agent - Quota Limit**\n\nAPI quota exceeded. Please wait and try again, or describe the error manually for text-based assistance."
            raise e
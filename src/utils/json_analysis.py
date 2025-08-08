import os
import json
from langchain_community.vectorstores import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings, ChatGoogleGenerativeAI
from langchain.docstore.document import Document
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.chains import RetrievalQA

# Optional: Suppress GRPC warnings
os.environ["GRPC_VERBOSITY"] = "ERROR"

# ✅ Set your Google API key
os.environ["GOOGLE_API_KEY"] = "AIzaSyBrqyMWenkH4hSQjBDs1lxoHqOdT9Gxe0Q"

def process_data(obj, path="root", parent_context=None, docs=None):
    if docs is None:
        docs = []
    
    if isinstance(obj, dict):
        dict_content = []
        for k, v in obj.items():
            if isinstance(v, (str, int, float, bool)) or v is None:
                dict_content.append(f"{k}: {v}")
        
        if dict_content:
            context_info = f"Context: {parent_context}\n" if parent_context else ""
            full_content = f"{context_info}Path: {path}\n" + "\n".join(dict_content)
            docs.append(Document(page_content=full_content, metadata={"path": path, "type": "record"}))
        
        for k, v in obj.items():
            new_context = f"{parent_context} -> {k}" if parent_context else k
            process_data(v, f"{path}.{k}", new_context, docs)
    
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            new_context = f"{parent_context}[{i}]" if parent_context else f"item[{i}]"
            process_data(item, f"{path}[{i}]", new_context, docs)
    
    else:
        context_info = f"Context: {parent_context}\n" if parent_context else ""
        content = f"{context_info}Path: {path}\nValue: {str(obj)}"
        docs.append(Document(page_content=content, metadata={"path": path, "type": "value"}))
    
    return docs

def initialize_json_system(json_path, agent_type="TIBCO"):
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        print(f"✅ JSON file loaded successfully from {json_path}")
    except FileNotFoundError:
        print(f"❌ JSON file not found at {json_path}")
        return None, None, None
    
    # Check if vector DB exists
    db_path = f"chroma_db_{agent_type.lower()}"
    embedding = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
    
    if os.path.exists(db_path):
        vectordb = Chroma(persist_directory=db_path, embedding_function=embedding)
    else:
        docs = process_data(data)
        splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=50)
        chunks = splitter.split_documents(docs)
        
        vectordb = Chroma.from_documents(
            documents=chunks,
            embedding=embedding,
            persist_directory=db_path
        )
        vectordb.persist()
    
    retriever = vectordb.as_retriever(search_kwargs={"k": 10})
    
    from langchain.chains.question_answering import load_qa_chain
    from langchain.prompts import PromptTemplate
    
    if agent_type.upper() == "TIBCO":
        prompt_template = """
You are a TIBCO technical support expert analyzing JSON data from TIBCO Issue Tracker. 
Use the following context to answer questions comprehensively.

Context:
{context}

Question: {question}

Instructions:
- Provide detailed TIBCO-specific information from the JSON data
- Include relevant ticket numbers, dates, and TIBCO component details
- For TIBCO issues, include RCA, status, and resolution details
- For TIBCO change requests, include approval dates and implementation details
- Present information in a clear, organized TIBCO format

Answer:"""
    else:
        prompt_template = """
You are an AI assistant specialized in analyzing JSON data. 
Use the following context to answer questions comprehensively.

Context:
{context}

Question: {question}

Instructions:
- Provide detailed information from the JSON data
- Include relevant ticket numbers, dates, and associated details
- Present information in a clear, organized manner

Answer:"""
    
    PROMPT = PromptTemplate(
        template=prompt_template,
        input_variables=["context", "question"]
    )
    
    qa_chain = load_qa_chain(
        llm=ChatGoogleGenerativeAI(model="gemini-1.5-flash", temperature=0.1),
        chain_type="stuff",
        prompt=PROMPT
    )
    
    return retriever, qa_chain, data

def enhanced_qa(question, retriever, qa_chain, data):
    docs = retriever.get_relevant_documents(question)
    
    # Find matching JSON objects
    matching_objects = find_matching_json_objects(question, data)
    
    if matching_objects:
        # Combine retrieved docs with complete matching objects
        full_context = "\n\n=== MATCHING DATA ===\n"
        for obj in matching_objects:
            for key, value in obj.items():
                if value and str(value).strip():
                    full_context += f"{key}: {value}\n"
            full_context += "\n---\n\n"
        
        # Add to document context
        enhanced_docs = docs + [Document(page_content=full_context)]
        result = qa_chain.run(input_documents=enhanced_docs, question=question)
    else:
        result = qa_chain.run(input_documents=docs, question=question)
    
    return result

def find_matching_json_objects(question, data):
    matching_objects = []
    question_lower = question.lower()
    
    # Search through all sections
    for section_name, section_data in data.items():
        if isinstance(section_data, list):
            for item in section_data:
                if isinstance(item, dict):
                    # Check if any field matches the question
                    item_str = json.dumps(item).lower()
                    if any(keyword in item_str for keyword in question_lower.split() if len(keyword) > 2):
                        matching_objects.append(item)
    
    return matching_objects

def query_json_data(question, json_path, agent_type="TIBCO"):
    """Main function to query JSON data with enhanced matching"""
    try:
        # First try direct JSON search for better matching
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Enhanced keyword matching
        question_lower = question.lower()
        question_words = [word for word in question_lower.split() if len(word) > 2]
        
        matches = []
        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    item_text = json.dumps(item, default=str).lower()
                    # Check if any significant words match
                    if any(word in item_text for word in question_words):
                        matches.append(item)
        
        if matches:
            # Format the response for Spotfire issues
            response_parts = []
            for match in matches[:3]:  # Limit to top 3 matches
                parts = []
                if 'Issue_ID' in match:
                    parts.append(f"**Issue ID:** {match['Issue_ID']}")
                if 'Issue_Type' in match:
                    parts.append(f"**Type:** {match['Issue_Type']}")
                if 'Description' in match:
                    parts.append(f"**Description:** {match['Description']}")
                if 'Solution' in match:
                    parts.append(f"**Solution:** {match['Solution']}")
                if 'Status' in match:
                    parts.append(f"**Status:** {match['Status']}")
                
                if parts:
                    response_parts.append("\n".join(parts))
            
            if response_parts:
                return "\n\n---\n\n".join(response_parts)
        
        # Fallback to vector search if no direct matches
        retriever, qa_chain, data = initialize_json_system(json_path, agent_type)
        if retriever is None:
            return None  # Return None instead of error message to trigger AI fallback
        
        answer = enhanced_qa(question, retriever, qa_chain, data)
        return answer
    except Exception as e:
        print(f"JSON query error: {e}")
        return None  # Return None to trigger AI fallback
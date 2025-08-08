import os
from typing import Optional, Tuple
from src.utils.google_drive_search import handle_user_query as google_drive_search
from src.utils.json_analysis import query_json_data
from langchain_google_genai import GoogleGenerativeAI
from langchain_community.vectorstores import Chroma
from config.tibco_config import FALLBACK_ENABLED, FALLBACK_TEMPERATURE, FALLBACK_MAX_TOKENS, GOOGLE_API_KEY

# Global cache for vector databases
_vector_db_cache = {}

def get_or_create_vector_db(json_path: str, agent_type: str):
    """
    Get cached vector DB or create if not exists
    """
    if not json_path or not os.path.exists(json_path):
        return None
    
    cache_key = f"{agent_type}_{json_path}"
    
    # Return cached if exists
    if cache_key in _vector_db_cache:
        return _vector_db_cache[cache_key]
    
    # Create vector DB path
    vector_db_path = f"vector_db_{agent_type.lower()}_{os.path.basename(json_path).split('.')[0]}"
    
    try:
        from langchain_google_genai import GoogleGenerativeAIEmbeddings
        embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001", google_api_key=GOOGLE_API_KEY)
        
        # Load existing vector DB if available
        if os.path.exists(vector_db_path):
            vector_db = Chroma(persist_directory=vector_db_path, embedding_function=embeddings)
            _vector_db_cache[cache_key] = vector_db
            return vector_db
        
        # Create new vector DB from JSON
        import json
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        documents = []
        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    content = "\n".join([f"{k}: {v}" for k, v in item.items() if v])
                    if content:
                        documents.append(content)
        
        if documents:
            vector_db = Chroma.from_texts(
                texts=documents,
                embedding=embeddings,
                persist_directory=vector_db_path,
                metadatas=[{"source": "json_data"}] * len(documents)
            )
            vector_db.persist()
            _vector_db_cache[cache_key] = vector_db
            return vector_db
    except Exception as e:
        print(f"Vector DB creation error: {e}")
    
    return None

def fast_json_search(query: str, json_path: str) -> str:
    """Fast JSON search without embeddings"""
    try:
        import json
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        query_lower = query.lower()
        matches = []
        
        # Simple keyword matching
        if isinstance(data, dict):
            for key, items in data.items():
                if isinstance(items, list):
                    for item in items[:5]:  # Limit to first 5 items
                        if isinstance(item, dict):
                            item_text = str(item).lower()
                            if any(word in item_text for word in query_lower.split()[:3]):  # First 3 words only
                                matches.append(item)
                                if len(matches) >= 2:  # Max 2 matches
                                    break
                if matches:
                    break
        
        if matches:
            result = []
            for match in matches:
                if isinstance(match, dict):
                    parts = [f"{k}: {v}" for k, v in match.items() if v and k in ['Issue Statement', 'Description', 'RCA', 'Status']][:3]
                    if parts:
                        result.append("\n".join(parts))
            return "\n\n---\n\n".join(result) if result else None
    except:
        pass
    return None

def search_query(query: str, agent_type: str, google_api_key: str, folder_id: str, json_path: str = None, vector_db=None) -> Tuple[str, str]:
    """
    Search flow: Google Drive → JSON Database → AI Assistant
    """
    # 1. Google Drive Search
    try:
        results = google_drive_search(query, agent_type.upper())
        if results:
            response_parts = []
            for result in results:
                response_parts.append(f"📄 **{result['name']}**\n🔗 {result['link']}\n\n{result['action_plan']}")
            if response_parts:
                return "\n\n---\n\n".join(response_parts), "Google Drive"
    except Exception:
        pass
    
    # 2. JSON Database Search (Enhanced)
    if json_path and os.path.exists(json_path):
        try:
            json_response = query_json_data(query, json_path, agent_type.upper())
            # Check if we got a valid response from JSON data
            if (json_response and 
                json_response.strip() and
                "Error processing" not in json_response and
                len(json_response.split()) > 5):  # Any meaningful response
                print(f"✅ JSON Database found relevant data for: {query[:50]}...")
                return json_response, "JSON Database"
            else:
                print(f"❌ JSON Database: No relevant data found for: {query[:50]}...")
        except Exception as e:
            print(f"❌ JSON Database error: {e}")
            pass
    
    # 3. AI Assistant (skip vector DB as requested)
    try:
        model = GoogleGenerativeAI(
            model="gemini-1.5-flash", 
            google_api_key=google_api_key, 
            temperature=0.1,
            max_output_tokens=250
        )
        
        prompt = f"As a {agent_type.upper()} support assistant, provide a helpful solution for: {query}"
        response = model.invoke(prompt)
        return response, "AI Assistant"
    except Exception as e:
        # Fallback to basic Gemini without agent context
        try:
            model = GoogleGenerativeAI(
                model="gemini-1.5-flash", 
                google_api_key=google_api_key, 
                temperature=0.3,
                max_output_tokens=200
            )
            response = model.invoke(f"Provide a helpful answer for: {query}")
            return response, "AI Assistant"
        except:
            return f"I understand you're asking about '{query}'. While I cannot access external resources right now, this appears to be a technical question that would benefit from consulting official documentation or technical resources.", "AI Assistant"

def process_query(query: str, agent_type: str, google_api_key: str, folder_id: str, json_path: str = None, vector_db=None) -> str:
    """Process query with source attribution"""
    response, source = search_query(query, agent_type, google_api_key, folder_id, json_path, vector_db)
    
    # Add appropriate source icon
    source_icons = {
        "Google Drive": "☁️",
        "JSON Database": "📊", 
        "Vector Database": "📋",
        "AI Assistant": "🤖",
        "System": "⚠️"
    }
    
    icon = source_icons.get(source, "📝")
    return f"{response}\n\n---\n*{icon} Response from: {source}*"
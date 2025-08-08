#!/usr/bin/env python3
"""
Vector DB Manager - Handles persistent vector database caching
"""

import os
import json
from langchain_community.vectorstores import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from config.tibco_config import GOOGLE_API_KEY, VECTOR_DB_CACHE_ENABLED, VECTOR_DB_PERSIST

class VectorDBManager:
    def __init__(self):
        self.cache = {}
        self.embeddings = GoogleGenerativeAIEmbeddings(
            model="models/embedding-001", 
            google_api_key=GOOGLE_API_KEY
        )
    
    def get_vector_db(self, json_path: str, agent_type: str):
        """Get or create vector DB with caching"""
        if not VECTOR_DB_CACHE_ENABLED or not json_path or not os.path.exists(json_path):
            return None
        
        cache_key = f"{agent_type}_{json_path}"
        
        # Return cached if exists
        if cache_key in self.cache:
            print(f"📋 Using cached vector DB for {agent_type}")
            return self.cache[cache_key]
        
        # Create vector DB path
        vector_db_path = f"vector_db_{agent_type.lower()}_{os.path.basename(json_path).split('.')[0]}"
        
        try:
            # Load existing if available and persistence enabled
            if VECTOR_DB_PERSIST and os.path.exists(vector_db_path):
                print(f"📋 Loading existing vector DB for {agent_type}")
                vector_db = Chroma(persist_directory=vector_db_path, embedding_function=self.embeddings)
                self.cache[cache_key] = vector_db
                return vector_db
            
            # Create new vector DB
            print(f"📋 Creating new vector DB for {agent_type}")
            vector_db = self._create_vector_db(json_path, vector_db_path)
            if vector_db:
                self.cache[cache_key] = vector_db
            return vector_db
            
        except Exception as e:
            print(f"❌ Vector DB error for {agent_type}: {e}")
            return None
    
    def _create_vector_db(self, json_path: str, vector_db_path: str):
        """Create vector DB from JSON file"""
        try:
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
                    embedding=self.embeddings,
                    persist_directory=vector_db_path,
                    metadatas=[{"source": "json_data"}] * len(documents)
                )
                if VECTOR_DB_PERSIST:
                    vector_db.persist()
                return vector_db
        except Exception as e:
            print(f"❌ Error creating vector DB: {e}")
        
        return None
    
    def clear_cache(self):
        """Clear vector DB cache"""
        self.cache.clear()
        print("📋 Vector DB cache cleared")

# Global instance
vector_db_manager = VectorDBManager()
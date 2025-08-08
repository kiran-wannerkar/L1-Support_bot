from search_operations import process_query

def handle_query(query: str, agent_type: str, google_api_key: str, folder_id: str, json_path: str = None, vector_db=None) -> str:
    """Handle user query with unified search"""
    return process_query(query, agent_type, google_api_key, folder_id, json_path, vector_db)
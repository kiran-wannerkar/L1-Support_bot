import json
import os

def search_json_fast(query: str, json_path: str):
    if not os.path.exists(json_path):
        return None
    
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        query_words = query.lower().split()[:2]
        
        if isinstance(data, dict) and 'Issues_2025' in data:
            for item in data['Issues_2025'][:5]:
                if isinstance(item, dict):
                    text = str(item.get('Issue Statement', '') + ' ' + item.get('Description', '')).lower()
                    if any(word in text for word in query_words):
                        result = []
                        if item.get('Issue Statement'):
                            result.append(f"**Issue:** {item['Issue Statement']}")
                        if item.get('RCA'):
                            result.append(f"**Solution:** {item['RCA']}")
                        return "\n\n".join(result)
        return None
    except:
        return None

def get_quick_response(query: str, agent_type: str = "TIBCO") -> str:
    json_path = r'JSW_Issue_Tracker.json'
    json_result = search_json_fast(query, json_path)
    
    if json_result:
        return f"{json_result}\n\n---\n*📊 JSON Database*"
    
    return f"No specific solution found for '{query}'. Contact support for assistance.\n\n---\n*⚠️ System*"
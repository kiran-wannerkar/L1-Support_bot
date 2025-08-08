#!/usr/bin/env python3
"""
Test search functionality
"""

import sys
import os
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from search_operations import search_query
from config.tibco_config import GOOGLE_API_KEY, FOLDER_ID, PROJECT_CONFIGS

def test_search():
    query = "Not Able to connect to the EMS Servers 10.10.50.196 and 10.10.50.198"
    agent_type = "tibco"
    json_path = PROJECT_CONFIGS.get('jsw', {}).get('EXCEL_PATH')
    
    print(f"Testing query: {query}")
    print(f"JSON path: {json_path}")
    print(f"File exists: {os.path.exists(json_path) if json_path else False}")
    
    response, source = search_query(query, agent_type, GOOGLE_API_KEY, FOLDER_ID, json_path, None)
    
    print(f"\nResponse: {response}")
    print(f"Source: {source}")

if __name__ == "__main__":
    test_search()
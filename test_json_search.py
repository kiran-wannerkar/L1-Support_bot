#!/usr/bin/env python3
"""
Test script to verify JSON search functionality
"""

import sys
import os
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.utils.json_analysis import query_json_data

def test_json_search():
    """Test JSON search with sample queries"""
    json_path = r"C:\Users\wannerkar.k_isteer\Support Bot\support_bot\data\spotfire_issues_200.json"
    
    print("🔍 Testing JSON Search Functionality")
    print(f"📁 JSON Path: {json_path}")
    print(f"📁 File exists: {'✅' if os.path.exists(json_path) else '❌'}")
    
    if not os.path.exists(json_path):
        print("❌ JSON file not found!")
        return
    
    # Test queries based on your JSON data
    test_queries = [
        "bar chart",
        "visualization",
        "SQL Server connection",
        "database connection",
        "performance",
        "dashboard loading",
        "scatter plot",
        "date filter"
    ]
    
    print("\n" + "="*50)
    print("🧪 TESTING QUERIES")
    print("="*50)
    
    for query in test_queries:
        print(f"\n🔍 Query: '{query}'")
        print("-" * 30)
        
        try:
            result = query_json_data(query, json_path, "SPOTFIRE")
            if result:
                print(f"✅ Found result:")
                print(result[:200] + "..." if len(result) > 200 else result)
            else:
                print("❌ No result found")
        except Exception as e:
            print(f"❌ Error: {e}")
        
        print("-" * 30)

if __name__ == "__main__":
    test_json_search()
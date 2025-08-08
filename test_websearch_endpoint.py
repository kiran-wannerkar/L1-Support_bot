#!/usr/bin/env python3
"""
Test script for web search endpoint
"""

import requests
import json

def test_websearch_endpoint():
    """Test the web search endpoint"""
    print("Testing Web Search Endpoint")
    print("=" * 40)
    
    # Test data
    test_query = "what is tibco"
    url = "http://localhost:5000/api/websearch"
    
    payload = {
        "query": test_query
    }
    
    try:
        print(f"Sending request to: {url}")
        print(f"Query: {test_query}")
        
        response = requests.post(url, json=payload, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            print(f"\nResponse received:")
            print(f"Status: {response.status_code}")
            print(f"Response length: {len(data.get('response', ''))}")
            print(f"\nFormatted Response:")
            print("-" * 40)
            print(data.get('response', 'No response'))
        else:
            print(f"Error: {response.status_code}")
            print(f"Response: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to server. Make sure the Flask app is running.")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_websearch_endpoint()
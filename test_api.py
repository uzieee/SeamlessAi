#!/usr/bin/env python3
"""
Seamless.ai API Diagnostics - Test authentication and find working endpoints
"""

import requests
import sys

def test_api(api_key):
    """Test various API endpoints"""
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    print("🔧 Testing Seamless.ai API")
    print("=" * 60)
    
    # Test 1: Check authentication
    print("\n1️⃣  Testing Authentication...")
    auth_endpoints = [
        "https://api.seamless.ai/rest/v1/me",
        "https://api.seamless.ai/v1/me", 
        "https://api.seamless.ai/api/v1/me",
    ]
    
    for endpoint in auth_endpoints:
        try:
            resp = requests.get(endpoint, headers=headers, timeout=5)
            print(f"   {endpoint}: {resp.status_code}")
            if resp.status_code == 200:
                print(f"   ✅ SUCCESS! Response: {resp.json()}")
                break
        except Exception as e:
            print(f"   {endpoint}: Error - {e}")
    
    # Test 2: List base endpoints
    print("\n2️⃣  Testing Common Endpoints...")
    base_urls = [
        "https://api.seamless.ai",
        "https://api.seamless.ai/",
        "https://api.seamless.ai/api",
        "https://api.seamless.ai/api/",
        "https://api.seamless.ai/v1",
        "https://api.seamless.ai/v1/",
    ]
    
    for base_url in base_urls:
        try:
            resp = requests.get(base_url, headers=headers, timeout=5)
            print(f"   {base_url}: {resp.status_code}")
        except Exception as e:
            print(f"   {base_url}: Error")
    
    # Test 3: Try direct search endpoints
    print("\n3️⃣  Testing Search Endpoints...")
    search_endpoints = [
        ("GET", "https://api.seamless.ai/search/companies"),
        ("POST", "https://api.seamless.ai/search/companies"),
        ("GET", "https://api.seamless.ai/companies/search"),
        ("POST", "https://api.seamless.ai/companies/search"),
        ("GET", "https://api.seamless.ai/rest/v1/search/companies"),
        ("POST", "https://api.seamless.ai/rest/v1/search/companies"),
    ]
    
    for method, endpoint in search_endpoints:
        try:
            if method == "POST":
                resp = requests.post(endpoint, headers=headers, json={"query": "test"}, timeout=5)
            else:
                resp = requests.get(endpoint, headers=headers, params={"query": "test"}, timeout=5)
            print(f"   {method:4} {endpoint}: {resp.status_code}")
            if resp.status_code != 404:
                print(f"        Response: {resp.text[:100]}")
        except Exception as e:
            print(f"   {method:4} {endpoint}: Error")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 test_api.py YOUR_API_KEY")
        sys.exit(1)
    
    api_key = sys.argv[1]
    test_api(api_key)

#!/usr/bin/env python3
"""
Seamless.ai Authentication Tester
Tests different authentication methods and headers
"""

import requests
import sys
import json

def test_auth(api_key):
    """Test different authentication methods"""
    
    print("🔐 Testing Authentication Methods")
    print("=" * 70)
    
    # Test different authorization header formats
    auth_methods = [
        ("Bearer token in header", {"Authorization": f"Bearer {api_key}"}),
        ("Basic auth (key:pass)", {"Authorization": f"Basic {api_key}"}),
        ("API Key header", {"X-API-Key": api_key, "Content-Type": "application/json"}),
        ("Authorization: ApiKey", {"Authorization": f"ApiKey {api_key}"}),
        ("No auth (just key)", {"Content-Type": "application/json"}),
    ]
    
    test_endpoints = [
        "https://api.seamless.ai/rest/v1/me",
        "https://api.seamless.ai/me",
    ]
    
    for endpoint in test_endpoints:
        print(f"\n📍 Testing: {endpoint}")
        print("-" * 70)
        
        for auth_name, headers in auth_methods:
            try:
                response = requests.get(endpoint, headers=headers, timeout=5)
                
                status = "✅" if response.status_code in [200, 401, 403] else "❌"
                print(f"{status} {auth_name:30} → Status: {response.status_code}")
                
                # If we get a meaningful response (not 404), show it
                if response.status_code != 404:
                    try:
                        print(f"   Response: {response.json()}")
                    except:
                        print(f"   Response: {response.text[:150]}")
                
            except requests.exceptions.ConnectionError:
                print(f"❌ {auth_name:30} → Connection Error")
            except requests.exceptions.Timeout:
                print(f"❌ {auth_name:30} → Timeout")
            except Exception as e:
                print(f"❌ {auth_name:30} → {str(e)[:50]}")
    
    # Test if API key itself is valid by checking its format
    print(f"\n🔑 API Key Analysis")
    print("-" * 70)
    print(f"Length: {len(api_key)} characters")
    print(f"Format check: {'Bearer token format' if len(api_key) > 50 else 'Short API key'}")
    print(f"Contains special chars: {any(c in api_key for c in ['/', '+', '='])}")
    
    # Try a simple test with explicit headers
    print(f"\n🧪 Direct Request Test")
    print("-" * 70)
    
    try:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "Python-Requests/2.0"
        }
        
        resp = requests.get("https://api.seamless.ai/rest/v1/me", headers=headers, timeout=10)
        print(f"Status Code: {resp.status_code}")
        print(f"Headers Sent: {json.dumps(dict(headers), indent=2)}")
        print(f"Response Status: {resp.status_code}")
        print(f"Response Text: {resp.text[:200]}")
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 test_auth.py YOUR_API_KEY")
        print("\nThis will test various authentication methods to identify the issue.")
        sys.exit(1)
    
    api_key = sys.argv[1]
    test_auth(api_key)

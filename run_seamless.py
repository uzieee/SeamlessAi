#!/usr/bin/env python3
"""
Quick Seamless.ai Company Data Fetcher
Usage: python3 run_seamless.py YOUR_API_KEY "company_name"
"""

import requests
import json
import sys

def fetch_company_data(api_key, company_name):
    """Fetch company and owner information"""
    
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    print(f"\n🔍 Searching for: {company_name}")
    print("=" * 60)
    
    # Try different endpoint variations
    endpoints_to_try = [
        ("https://api.seamless.ai/rest/v1/companies/search", "POST"),
        ("https://api.seamless.ai/rest/v1.0/companies/search", "POST"),
        ("https://api.seamless.ai/v1/companies/search", "POST"),
        ("https://api.seamless.ai/api/v1/search/companies", "GET"),
    ]
    
    search_response = None
    successful_endpoint = None
    
    for endpoint, method in endpoints_to_try:
        try:
            print(f"Trying {method} {endpoint}...")
            
            if method == "POST":
                payload = {"query": company_name, "limit": 5}
                search_response = requests.post(endpoint, headers=headers, json=payload, timeout=5)
            else:
                params = {"query": company_name, "limit": 5}
                search_response = requests.get(endpoint, headers=headers, params=params, timeout=5)
            
            if search_response.status_code == 200:
                successful_endpoint = endpoint
                print(f"✅ Success with: {method} {endpoint}\n")
                break
            else:
                print(f"❌ Got {search_response.status_code}")
        except Exception as e:
            print(f"❌ Error: {e}")
            continue
    
    if not search_response or search_response.status_code != 200:
        print(f"\n❌ API Error: {search_response.status_code if search_response else 'No response'}")
        if search_response:
            print(f"Response: {search_response.text}")
        return
    
    try:
        search_data = search_response.json()
        
        print("Raw Response:")
        print(json.dumps(search_data, indent=2))
        
        # Step 2: If company found, get detailed info
        if search_data.get("data") and len(search_data["data"]) > 0:
            company = search_data["data"][0]
            company_id = company.get("id")
            company_name_result = company.get("name")
            
            print(f"\n📊 Company Found: {company_name_result}")
            print("=" * 60)
            print(json.dumps(company, indent=2))
            
            # Step 3: Get contacts (owner information)
            print(f"\n👥 Fetching contacts for {company_name_result}...")
            print("=" * 60)
            
            contacts_url = f"https://api.seamless.ai/rest/v1/organizations/{company_id}/contacts"
            contacts_response = requests.get(contacts_url, headers=headers)
            
            if contacts_response.status_code == 200:
                contacts_data = contacts_response.json()
                print(json.dumps(contacts_data, indent=2))
                
                # Step 4: Extract owner info
                print(f"\n🎯 OWNER & EXECUTIVE INFORMATION")
                print("=" * 60)
                
                if contacts_data.get("data"):
                    for contact in contacts_data["data"]:
                        roles = contact.get("roles", [])
                        if isinstance(roles, str):
                            roles = [roles]
                        
                        # Check if this is an owner or executive
                        role_str = " ".join([str(r).lower() for r in roles])
                        if any(x in role_str for x in ["owner", "founder", "ceo", "executive"]):
                            print(f"\n👤 Name: {contact.get('name', 'N/A')}")
                            print(f"   Title: {contact.get('title', 'N/A')}")
                            print(f"   Email: {contact.get('email', 'N/A')}")
                            print(f"   Phone: {contact.get('phone', 'N/A')}")
                            print(f"   LinkedIn: {contact.get('linkedin_url', 'N/A')}")
                            print(f"   Roles: {', '.join(map(str, roles))}")
                            print("-" * 60)
            else:
                print(f"Could not fetch contacts: {contacts_response.status_code}")
                print(contacts_response.text)
        else:
            print("❌ No companies found in response")
    
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 run_seamless.py YOUR_API_KEY 'company_name'")
        print("\nExample:")
        print("  python3 run_seamless.py 'your_api_key_here' 'Google'")
        sys.exit(1)
    
    api_key = sys.argv[1]
    company = " ".join(sys.argv[2:])  # Join remaining args in case company name has spaces
    
    fetch_company_data(api_key, company)

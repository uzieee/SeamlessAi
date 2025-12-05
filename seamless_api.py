#!/usr/bin/env python3
"""
Seamless.ai API Client - CORRECTED
Uses the correct base URL: https://api.seamless.ai/api/client/v1/
Authentication: Token API_KEY (not Bearer)
"""

import requests
import json
import sys

def fetch_company_data(api_key, company_name):
    """Fetch company and owner information using correct Seamless.ai API"""
    
    # CORRECT HEADERS - using 'Token' not 'Bearer'
    headers = {
        "Token": api_key,
        "Content-Type": "application/json"
    }
    
    base_url = "https://api.seamless.ai/api/client/v1"
    
    print(f"\n🔍 Searching for: {company_name}")
    print("=" * 70)
    
    try:
        # Step 1: Search for contacts by company name
        search_url = f"{base_url}/search/contacts"
        search_payload = {
            "companyName": [company_name],
            "limit": 50,
            "page": 1
        }
        
        print(f"📍 Calling: POST {search_url}")
        print(f"📝 Payload: {json.dumps(search_payload, indent=2)}")
        print("-" * 70)
        
        search_response = requests.post(search_url, headers=headers, json=search_payload, timeout=10)
        
        print(f"✅ Status Code: {search_response.status_code}")
        
        if search_response.status_code != 200:
            print(f"❌ Error Response:")
            print(search_response.text)
            return
        
        search_data = search_response.json()
        print(f"\n✅ API Response:")
        print(json.dumps(search_data, indent=2))
        
        # Extract contact information
        if search_data.get("data") and len(search_data["data"]) > 0:
            print(f"\n\n🎯 COMPANY & EXECUTIVE INFORMATION:")
            print("=" * 70)
            
            # Group by company for better readability
            companies = {}
            for contact in search_data["data"]:
                company = contact.get('company', 'Unknown')
                if company not in companies:
                    companies[company] = []
                companies[company].append(contact)
            
            # Display organized by company
            for company_name, contacts in companies.items():
                print(f"\n� Company: {company_name}")
                print(f"   Founded: {contacts[0].get('companyFoundedOn', 'N/A')}")
                print(f"   Industry: {', '.join(contacts[0].get('industries', []))}")
                print(f"   Employees: {contacts[0].get('employeeSizeRange', 'N/A')}")
                print(f"   Domain: {contacts[0].get('domain', 'N/A')}")
                print(f"   City: {contacts[0].get('companyCity', 'N/A')}, {contacts[0].get('companyState', 'N/A')}")
                print(f"   LinkedIn: {contacts[0].get('companyLIProfileUrl', 'N/A')}")
                print("-" * 70)
                
                # List executives (CEO, President, VP, etc.)
                for contact in contacts[:10]:  # Show top 10 per company
                    title = contact.get('title', 'N/A')
                    seniority = contact.get('seniority', 'N/A')
                    
                    print(f"\n   👤 {contact.get('name', 'N/A')}")
                    print(f"      Title: {title}")
                    print(f"      Level: {seniority}")
                    print(f"      Department: {contact.get('department', 'N/A')}")
                    print(f"      Location: {contact.get('city', 'N/A')}, {contact.get('state', 'N/A')}")
                    print(f"      LinkedIn: {contact.get('liUrl', 'N/A')}")
                    print(f"      Last Updated: {contact.get('lastModifiedAt', 'N/A')}")
        else:
            print("❌ No contacts found in response")
    
    except requests.exceptions.Timeout:
        print("❌ Request timed out")
    except requests.exceptions.ConnectionError:
        print("❌ Connection error - API may be unreachable")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 seamless_api.py YOUR_API_KEY 'company_name'")
        print("\nExample:")
        print("  python3 seamless_api.py 'your_api_key_here' 'Google'")
        print("\nNote: This script uses the CORRECT authentication method:")
        print("  Header: Token API_KEY (not Bearer)")
        print("  Base URL: https://api.seamless.ai/api/client/v1/")
        sys.exit(1)
    
    api_key = sys.argv[1]
    company = " ".join(sys.argv[2:])
    
    fetch_company_data(api_key, company)

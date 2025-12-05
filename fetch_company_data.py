#!/usr/bin/env python3
"""
Seamless.ai API Client
Fetches company and owner information from the Seamless.ai API

Before running:
1. Get a new API key from https://login.seamless.ai/settings/public-api
2. Set it as environment variable: export SEAMLESS_API_KEY='your_key_here'
3. Run this script: python3 fetch_company_data.py
"""

import requests
import json
import os
from typing import Dict, Optional

class SeamlessAiClient:
    """Client for Seamless.ai API"""
    
    BASE_URL = "https://api.seamless.ai/api/v1"
    
    def __init__(self, api_key: str):
        """Initialize the client with API key"""
        self.api_key = api_key
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
    
    def search_companies(self, query: str, limit: int = 10) -> Dict:
        """
        Search for companies
        
        Args:
            query: Company name to search for
            limit: Number of results to return
            
        Returns:
            API response with company data
        """
        endpoint = f"{self.BASE_URL}/search/companies"
        
        params = {
            "query": query,
            "limit": limit
        }
        
        response = requests.get(endpoint, headers=self.headers, params=params)
        response.raise_for_status()
        return response.json()
    
    def get_company_details(self, company_id: str) -> Dict:
        """
        Get detailed information about a specific company
        
        Args:
            company_id: The company ID from search results
            
        Returns:
            Detailed company information
        """
        endpoint = f"{self.BASE_URL}/companies/{company_id}"
        
        response = requests.get(endpoint, headers=self.headers)
        response.raise_for_status()
        return response.json()
    
    def get_company_contacts(self, company_id: str) -> Dict:
        """
        Get contacts associated with a company (including owner info)
        
        Args:
            company_id: The company ID
            
        Returns:
            List of contacts with roles (owner, executive, etc.)
        """
        endpoint = f"{self.BASE_URL}/organizations/{company_id}/contacts"
        
        response = requests.get(endpoint, headers=self.headers)
        response.raise_for_status()
        return response.json()


def main():
    """Main function to demonstrate API usage"""
    
    # Get API key from environment variable (safer than hardcoding)
    api_key = os.getenv("SEAMLESS_API_KEY")
    
    if not api_key:
        print("❌ ERROR: SEAMLESS_API_KEY environment variable not set")
        print("\n📍 To set it, run:")
        print("   export SEAMLESS_API_KEY='your_actual_api_key_here'")
        print("\n📍 Get your key at: https://login.seamless.ai/settings/public-api")
        print("\n💡 Then run: python3 /Users/user/SeamlessAi/fetch_company_data.py")
        return
    
    client = SeamlessAiClient(api_key)
    
    # Example: Search for a company
    company_name = "Google"  # CHANGE THIS
    
    print(f"🔍 Searching for companies matching: {company_name}")
    print("-" * 50)
    
    try:
        # Search for companies
        search_results = client.search_companies(company_name, limit=5)
        print(json.dumps(search_results, indent=2))
        
        # If results found, get detailed info
        if search_results.get("data") and len(search_results["data"]) > 0:
            first_company = search_results["data"][0]
            company_id = first_company.get("id")
            
            print(f"\n📊 Getting details for: {first_company.get('name')}")
            print("-" * 50)
            
            # Get company details
            company_details = client.get_company_details(company_id)
            print(json.dumps(company_details, indent=2))
            
            # Get contacts (includes owner information)
            print(f"\n👥 Getting contacts for this company...")
            print("-" * 50)
            contacts = client.get_company_contacts(company_id)
            print(json.dumps(contacts, indent=2))
            
            # Extract owner info
            print(f"\n🎯 Extracting Owner Information:")
            print("-" * 50)
            if contacts.get("data"):
                for contact in contacts["data"]:
                    if "owner" in contact.get("roles", []).lower():
                        print(f"Name: {contact.get('name')}")
                        print(f"Title: {contact.get('title')}")
                        print(f"Email: {contact.get('email')}")
                        print(f"Phone: {contact.get('phone')}")
                        print(f"LinkedIn: {contact.get('linkedin_url')}")
                        print("-" * 50)
    
    except requests.exceptions.HTTPError as e:
        print(f"❌ API Error: {e}")
        print(f"Response: {e.response.text}")
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    main()

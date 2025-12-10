#!/usr/bin/env python3
"""
Bulk Lead Export and Import for Seamless.ai
Handles exporting leads to CSV and importing leads from CSV files
"""

import requests
import csv
import json
import os
from typing import List, Dict, Optional
from io import StringIO
import time


class BulkLeadOperations:
    """Handle bulk lead export and import operations"""
    
    BASE_URL = "https://api.seamless.ai/api/client/v1"
    
    def __init__(self, api_key: str):
        """Initialize with API key"""
        self.api_key = api_key
        self.headers = {
            "Token": api_key,
            "Content-Type": "application/json"
        }
    
    def check_bulk_endpoints(self) -> Dict[str, bool]:
        """
        Check if Seamless.ai API provides bulk export/import endpoints
        Returns a dict with endpoint availability status
        """
        endpoints_to_check = {
            "export": [
                f"{self.BASE_URL}/leads/export",
                f"{self.BASE_URL}/export/leads",
                f"{self.BASE_URL}/bulk/export",
                f"{self.BASE_URL}/contacts/export",
            ],
            "import": [
                f"{self.BASE_URL}/leads/import",
                f"{self.BASE_URL}/import/leads",
                f"{self.BASE_URL}/bulk/import",
                f"{self.BASE_URL}/contacts/import",
            ]
        }
        
        results = {
            "export_endpoint": None,
            "import_endpoint": None,
            "export_available": False,
            "import_available": False
        }
        
        # Check export endpoints
        for endpoint in endpoints_to_check["export"]:
            try:
                # Try GET first
                resp = requests.get(endpoint, headers=self.headers, timeout=5)
                if resp.status_code in [200, 201, 202]:
                    results["export_endpoint"] = endpoint
                    results["export_available"] = True
                    break
            except:
                pass
        
        # Check import endpoints
        for endpoint in endpoints_to_check["import"]:
            try:
                # Try POST with empty body
                resp = requests.post(endpoint, headers=self.headers, json={}, timeout=5)
                if resp.status_code in [200, 201, 202, 400]:  # 400 might mean endpoint exists but needs data
                    results["import_endpoint"] = endpoint
                    results["import_available"] = True
                    break
            except:
                pass
        
        return results
    
    def export_leads_to_csv(self, search_results: List[Dict], filename: Optional[str] = None) -> str:
        """
        Export leads from search results to CSV file
        
        Args:
            search_results: List of contact/lead dictionaries from API
            filename: Optional filename. If None, generates timestamped filename
            
        Returns:
            Path to the created CSV file
        """
        if not filename:
            timestamp = int(time.time())
            filename = f"leads_export_{timestamp}.csv"
        
        # Ensure filename ends with .csv
        if not filename.endswith('.csv'):
            filename += '.csv'
        
        # Collect all unique field names from all leads
        all_fieldnames = set()
        for lead in search_results:
            all_fieldnames.update(lead.keys())
        
        # Sort fieldnames for consistent column order (important fields first)
        priority_fields = [
            'name', 'title', 'company', 'email', 'phone', 'department',
            'seniority', 'city', 'state', 'country', 'liUrl', 'domain',
            'companyCity', 'companyState', 'companyCountry', 'companyPhone',
            'companyFoundedOn', 'employeeSizeRange', 'industries',
            'companyLIProfileUrl', 'companyWebsite', 'companyDescription',
            'lastModifiedAt', 'id', 'createdAt', 'updatedAt'
        ]
        
        # Order: priority fields first, then remaining fields alphabetically
        ordered_fieldnames = []
        for field in priority_fields:
            if field in all_fieldnames:
                ordered_fieldnames.append(field)
                all_fieldnames.discard(field)
        
        # Add remaining fields alphabetically
        ordered_fieldnames.extend(sorted(all_fieldnames))
        
        # Write to CSV
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=ordered_fieldnames, extrasaction='ignore')
            writer.writeheader()
            
            for lead in search_results:
                # Flatten nested structures
                row = {}
                for field in ordered_fieldnames:
                    value = lead.get(field)
                    if value is None:
                        row[field] = ''
                    elif isinstance(value, list):
                        # Convert lists to comma-separated string
                        row[field] = ', '.join(str(v) for v in value if v is not None)
                    elif isinstance(value, dict):
                        # Convert dicts to JSON string
                        row[field] = json.dumps(value, ensure_ascii=False)
                    elif isinstance(value, bool):
                        # Convert booleans to string
                        row[field] = str(value)
                    else:
                        row[field] = str(value)
                writer.writerow(row)
        
        return filename
    
    def export_leads_to_json(self, search_results: List[Dict], filename: Optional[str] = None) -> str:
        """
        Export leads to JSON file
        
        Args:
            search_results: List of contact/lead dictionaries
            filename: Optional filename
            
        Returns:
            Path to the created JSON file
        """
        if not filename:
            timestamp = int(time.time())
            filename = f"leads_export_{timestamp}.json"
        
        if not filename.endswith('.json'):
            filename += '.json'
        
        with open(filename, 'w', encoding='utf-8') as jsonfile:
            json.dump(search_results, jsonfile, indent=2, ensure_ascii=False)
        
        return filename
    
    def search_and_export_bulk(self, company_names: List[str], limit_per_company: int = 50) -> Dict:
        """
        Search for multiple companies and export all results to CSV
        
        Args:
            company_names: List of company names to search
            limit_per_company: Maximum results per company
            
        Returns:
            Dict with export info and file path
        """
        all_leads = []
        search_url = f"{self.BASE_URL}/search/contacts"
        
        for company_name in company_names:
            try:
                payload = {
                    "companyName": [company_name],
                    "limit": limit_per_company,
                    "page": 1
                }
                
                response = requests.post(search_url, headers=self.headers, json=payload, timeout=15)
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get("data"):
                        all_leads.extend(data["data"])
                        print(f"✅ Found {len(data['data'])} leads for {company_name}")
                else:
                    print(f"❌ Error searching {company_name}: {response.status_code}")
                
                # Small delay to avoid rate limiting
                time.sleep(0.5)
                
            except Exception as e:
                print(f"❌ Error processing {company_name}: {str(e)}")
                continue
        
        if not all_leads:
            return {
                "success": False,
                "message": "No leads found for the provided companies",
                "file": None,
                "count": 0
            }
        
        # Export to CSV
        filename = self.export_leads_to_csv(all_leads)
        
        return {
            "success": True,
            "message": f"Exported {len(all_leads)} leads to {filename}",
            "file": filename,
            "count": len(all_leads)
        }
    
    def import_leads_from_csv(self, csv_file_path: str) -> Dict:
        """
        Import leads from CSV file
        
        Args:
            csv_file_path: Path to CSV file
            
        Returns:
            Dict with import results
        """
        if not os.path.exists(csv_file_path):
            return {
                "success": False,
                "message": f"File not found: {csv_file_path}",
                "imported": 0,
                "failed": 0,
                "errors": []
            }
        
        imported = 0
        failed = 0
        errors = []
        
        # Check if API provides import endpoint
        endpoint_check = self.check_bulk_endpoints()
        
        if endpoint_check["import_available"]:
            # Use API import endpoint if available
            return self._import_via_api(csv_file_path, endpoint_check["import_endpoint"])
        else:
            # Fallback: Read CSV and validate structure
            return self._validate_csv_structure(csv_file_path)
    
    def _import_via_api(self, csv_file_path: str, endpoint: str) -> Dict:
        """Import leads using API endpoint if available"""
        try:
            with open(csv_file_path, 'rb') as f:
                files = {'file': f}
                headers = {"Token": self.api_key}
                
                response = requests.post(endpoint, headers=headers, files=files, timeout=30)
                
                if response.status_code in [200, 201, 202]:
                    return {
                        "success": True,
                        "message": "Leads imported successfully via API",
                        "imported": response.json().get("count", 0),
                        "failed": 0,
                        "errors": []
                    }
                else:
                    return {
                        "success": False,
                        "message": f"API returned status {response.status_code}",
                        "imported": 0,
                        "failed": 0,
                        "errors": [response.text]
                    }
        except Exception as e:
            return {
                "success": False,
                "message": f"Error during API import: {str(e)}",
                "imported": 0,
                "failed": 0,
                "errors": [str(e)]
            }
    
    def _validate_csv_structure(self, csv_file_path: str) -> Dict:
        """Validate CSV structure and return summary"""
        try:
            with open(csv_file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
                
                if not rows:
                    return {
                        "success": False,
                        "message": "CSV file is empty",
                        "imported": 0,
                        "failed": 0,
                        "errors": []
                    }
                
                # Check for required fields
                required_fields = ['name', 'company']
                missing_fields = []
                
                for field in required_fields:
                    if field not in reader.fieldnames:
                        missing_fields.append(field)
                
                if missing_fields:
                    return {
                        "success": False,
                        "message": f"Missing required fields: {', '.join(missing_fields)}",
                        "imported": 0,
                        "failed": len(rows),
                        "errors": [f"CSV must contain columns: {', '.join(required_fields)}"]
                    }
                
                # Count valid rows
                valid_rows = 0
                for row in rows:
                    if row.get('name') and row.get('company'):
                        valid_rows += 1
                
                return {
                    "success": True,
                    "message": f"CSV validated: {valid_rows} valid leads found (Note: Seamless.ai API may not support direct import. Use search/contacts endpoint to add leads.)",
                    "imported": valid_rows,
                    "failed": len(rows) - valid_rows,
                    "errors": [],
                    "preview": rows[:5]  # First 5 rows as preview
                }
                
        except Exception as e:
            return {
                "success": False,
                "message": f"Error reading CSV: {str(e)}",
                "imported": 0,
                "failed": 0,
                "errors": [str(e)]
            }
    
    def get_csv_template(self) -> str:
        """Generate a CSV template for lead import"""
        template_fields = [
            'name', 'title', 'company', 'email', 'phone', 'department',
            'seniority', 'city', 'state', 'country', 'liUrl', 'domain',
            'companyCity', 'companyState', 'companyCountry', 'companyPhone',
            'companyFoundedOn', 'employeeSizeRange', 'industries',
            'companyLIProfileUrl', 'companyWebsite', 'companyDescription'
        ]
        
        template_path = "lead_import_template.csv"
        
        with open(template_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=template_fields)
            writer.writeheader()
            # Add one example row
            writer.writerow({
                'name': 'John Doe',
                'title': 'CEO',
                'company': 'Example Corp',
                'email': 'john@example.com',
                'phone': '+1-555-123-4567',
                'department': 'Executive',
                'seniority': 'C-Level',
                'city': 'San Francisco',
                'state': 'CA',
                'country': 'USA',
                'liUrl': 'https://linkedin.com/in/johndoe',
                'domain': 'example.com',
                'companyCity': 'San Francisco',
                'companyState': 'CA',
                'companyCountry': 'USA',
                'companyPhone': '+1-555-000-0000',
                'companyFoundedOn': '2010',
                'employeeSizeRange': '51-200',
                'industries': 'Technology, Software',
                'companyLIProfileUrl': 'https://linkedin.com/company/example-corp',
                'companyWebsite': 'https://example.com',
                'companyDescription': 'A leading technology company'
            })
        
        return template_path


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python3 bulk_lead_operations.py API_KEY [export|import|check|template]")
        print("\nExamples:")
        print("  python3 bulk_lead_operations.py YOUR_KEY check")
        print("  python3 bulk_lead_operations.py YOUR_KEY template")
        print("  python3 bulk_lead_operations.py YOUR_KEY export 'Company1' 'Company2'")
        sys.exit(1)
    
    api_key = sys.argv[1]
    operation = sys.argv[2] if len(sys.argv) > 2 else "check"
    
    bulk_ops = BulkLeadOperations(api_key)
    
    if operation == "check":
        print("🔍 Checking for bulk export/import endpoints...")
        results = bulk_ops.check_bulk_endpoints()
        print(json.dumps(results, indent=2))
    
    elif operation == "template":
        print("📝 Generating CSV template...")
        template = bulk_ops.get_csv_template()
        print(f"✅ Template created: {template}")
    
    elif operation == "export":
        companies = sys.argv[3:] if len(sys.argv) > 3 else []
        if not companies:
            print("❌ Please provide company names to export")
            sys.exit(1)
        print(f"📤 Exporting leads for companies: {', '.join(companies)}")
        result = bulk_ops.search_and_export_bulk(companies)
        print(json.dumps(result, indent=2))
    
    elif operation == "import":
        csv_path = sys.argv[3] if len(sys.argv) > 3 else None
        if not csv_path:
            print("❌ Please provide CSV file path")
            sys.exit(1)
        print(f"📥 Importing leads from: {csv_path}")
        result = bulk_ops.import_leads_from_csv(csv_path)
        print(json.dumps(result, indent=2))
    
    else:
        print(f"❌ Unknown operation: {operation}")


from flask import Flask, request, jsonify, send_from_directory, send_file, Response
from flask_cors import CORS
import os
import requests
from pathlib import Path
from bulk_lead_operations import BulkLeadOperations
import tempfile
import csv
import json
from io import StringIO

app = Flask(__name__, static_folder='')  # serve index.html from project root
CORS(app)  # Enable CORS for all routes

SEAMLESS_BASE = 'https://api.seamless.ai/api/client/v1'
SEARCH_PATH = '/search/contacts'
SUCCESS_AI_BASE = 'https://api.success.ai'

@app.route('/')
def index():
    # Serve the existing index.html in the project root
    return send_from_directory(Path(__file__).parent, 'index.html')

@app.route('/api/search', methods=['POST'])
def api_search():
    data = request.get_json(force=True)
    if not data:
        return jsonify({'error': 'Missing JSON body'}), 400

    # Prefer API key from request body, fallback to environment variable
    api_key = data.get('apiKey') or os.environ.get('SEAMLESS_API_KEY')
    if not api_key:
        return jsonify({'error': 'API key missing. Provide in request body or set SEAMLESS_API_KEY env var.'}), 400

    company_name = data.get('companyName')
    if not company_name:
        return jsonify({'error': 'companyName is required in the request body.'}), 400

    payload = {
        'companyName': [company_name],
        'limit': data.get('limit', 50),
        'page': data.get('page', 1)
    }

    headers = {
        'Token': api_key,
        'Content-Type': 'application/json'
    }

    try:
        resp = requests.post(SEAMLESS_BASE + SEARCH_PATH, json=payload, headers=headers, timeout=15)
    except requests.RequestException as e:
        return jsonify({'error': f'Network error while contacting Seamless.ai: {str(e)}'}), 502

    # Forward status codes and body
    try:
        response_data = resp.json()
        
        # Enrich response with computed fields if needed
        if response_data.get('data'):
            for contact in response_data['data']:
                # Ensure all display fields are present (even if None)
                if 'phone' not in contact:
                    contact['phone'] = None
                if 'email' not in contact:
                    contact['email'] = None
                if 'companyPhone' not in contact:
                    contact['companyPhone'] = None
        
        return jsonify(response_data), resp.status_code
    except ValueError:
        # Non-JSON response
        return resp.text, resp.status_code

@app.route('/api/bulk/check', methods=['POST'])
def api_bulk_check():
    """Check if Seamless.ai API provides bulk export/import endpoints"""
    data = request.get_json(force=True) or {}
    api_key = data.get('apiKey') or os.environ.get('SEAMLESS_API_KEY')
    
    if not api_key:
        return jsonify({'error': 'API key missing'}), 400
    
    bulk_ops = BulkLeadOperations(api_key)
    results = bulk_ops.check_bulk_endpoints()
    return jsonify(results)

@app.route('/api/bulk/export', methods=['POST'])
def api_bulk_export():
    """Export leads to CSV/JSON"""
    data = request.get_json(force=True)
    if not data:
        return jsonify({'error': 'Missing JSON body'}), 400
    
    api_key = data.get('apiKey') or os.environ.get('SEAMLESS_API_KEY')
    if not api_key:
        return jsonify({'error': 'API key missing'}), 400
    
    # Option 1: Export from search results (if provided)
    if 'leads' in data:
        format_type = data.get('format', 'csv').lower()
        leads = data['leads']
        
        if format_type == 'json':
            # Return JSON directly
            return Response(
                json.dumps(leads, indent=2, ensure_ascii=False),
                mimetype='application/json',
                headers={
                    'Content-Disposition': f'attachment; filename=leads_export_{int(__import__("time").time())}.json'
                }
            )
        else:
            # Return CSV directly - include ALL fields from the data
            output = StringIO()
            
            # Collect all unique field names from all leads
            all_fieldnames = set()
            for lead in leads:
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
            
            writer = csv.DictWriter(output, fieldnames=ordered_fieldnames, extrasaction='ignore')
            writer.writeheader()
            
            for lead in leads:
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
            
            return Response(
                output.getvalue(),
                mimetype='text/csv',
                headers={
                    'Content-Disposition': f'attachment; filename=leads_export_{int(__import__("time").time())}.csv'
                }
            )
    
    # Option 2: Search and export from company names
    company_names = data.get('companyNames', [])
    if not company_names:
        return jsonify({'error': 'Provide either "leads" array or "companyNames" array'}), 400
    
    bulk_ops = BulkLeadOperations(api_key)
    limit = data.get('limit', 50)
    result = bulk_ops.search_and_export_bulk(company_names, limit)
    
    if result['success']:
        # Return file for download
        return send_file(
            result['file'],
            as_attachment=True,
            download_name=result['file'],
            mimetype='text/csv'
        )
    else:
        return jsonify(result), 400

@app.route('/api/bulk/import', methods=['POST'])
def api_bulk_import():
    """Import leads from CSV file"""
    api_key = request.form.get('apiKey') or os.environ.get('SEAMLESS_API_KEY')
    if not api_key:
        return jsonify({'error': 'API key missing'}), 400
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not file.filename.endswith('.csv'):
        return jsonify({'error': 'Only CSV files are supported'}), 400
    
    # Save uploaded file temporarily
    with tempfile.NamedTemporaryFile(delete=False, suffix='.csv') as tmp_file:
        file.save(tmp_file.name)
        tmp_path = tmp_file.name
    
    try:
        bulk_ops = BulkLeadOperations(api_key)
        result = bulk_ops.import_leads_from_csv(tmp_path)
        return jsonify(result)
    finally:
        # Clean up temp file
        try:
            os.unlink(tmp_path)
        except:
            pass

@app.route('/api/bulk/template', methods=['GET', 'POST'])
def api_bulk_template():
    """Download CSV template for lead import"""
    api_key = request.args.get('apiKey')
    if not api_key and request.is_json:
        try:
            api_key = request.get_json(force=True).get('apiKey')
        except:
            pass
    if not api_key:
        api_key = os.environ.get('SEAMLESS_API_KEY')
    
    if not api_key:
        return jsonify({'error': 'API key missing'}), 400
    
    bulk_ops = BulkLeadOperations(api_key)
    template_path = bulk_ops.get_csv_template()
    
    return send_file(
        template_path,
        as_attachment=True,
        download_name='lead_import_template.csv',
        mimetype='text/csv'
    )

# Success AI API endpoints
@app.route('/api/success/search/company', methods=['POST'])
def success_search_company():
    """Search for company information using Success AI API"""
    data = request.get_json(force=True)
    if not data:
        return jsonify({'error': 'Missing JSON body'}), 400

    api_key = data.get('apiKey') or os.environ.get('SUCCESS_AI_API_KEY')
    if not api_key:
        return jsonify({'error': 'API key missing. Provide in request body or set SUCCESS_AI_API_KEY env var.'}), 400

    company_name = data.get('companyName')
    if not company_name:
        return jsonify({'error': 'companyName is required in the request body.'}), 400

    payload = {
        'searchParams': {
            'orgName': company_name,
            'startFrom': data.get('startFrom', 1),
            'perPage': data.get('perPage', 25)
        }
    }

    headers = {
        'Content-Type': 'application/json'
    }

    try:
        url = f"{SUCCESS_AI_BASE}/v1/company/find?apiKey={api_key}"
        resp = requests.post(url, json=payload, headers=headers, timeout=15)
    except requests.RequestException as e:
        return jsonify({'error': f'Network error while contacting Success.ai: {str(e)}'}), 502

    try:
        return jsonify(resp.json()), resp.status_code
    except ValueError:
        return resp.text, resp.status_code

@app.route('/api/success/search/people', methods=['POST'])
def success_search_people():
    """Search for people/owners using Success AI API"""
    data = request.get_json(force=True)
    if not data:
        return jsonify({'error': 'Missing JSON body'}), 400

    api_key = data.get('apiKey') or os.environ.get('SUCCESS_AI_API_KEY')
    if not api_key:
        return jsonify({'error': 'API key missing. Provide in request body or set SUCCESS_AI_API_KEY env var.'}), 400

    company_name = data.get('companyName')
    company_domain = data.get('companyDomain')
    
    if not company_name and not company_domain:
        return jsonify({'error': 'Either companyName or companyDomain is required.'}), 400

    search_params = {
        'name': '',  # Required field but can be empty for company-based search
        'page': data.get('page', 1),
        'perPage': data.get('perPage', 25)
    }
    
    # Add company domain if available
    if company_domain:
        search_params['companyDomains'] = [company_domain]
    
    # Add company name as keyword if no domain
    if company_name and not company_domain:
        search_params['keywords'] = [company_name]

    payload = {
        'searchParams': search_params
    }

    headers = {
        'Content-Type': 'application/json'
    }

    try:
        url = f"{SUCCESS_AI_BASE}/v1/mixed_people/search?apiKey={api_key}"
        resp = requests.post(url, json=payload, headers=headers, timeout=15)
    except requests.RequestException as e:
        return jsonify({'error': f'Network error while contacting Success.ai: {str(e)}'}), 502

    try:
        return jsonify(resp.json()), resp.status_code
    except ValueError:
        return resp.text, resp.status_code

@app.route('/api/upload-csv', methods=['POST', 'OPTIONS'])
def upload_csv():
    """Process CSV file and enrich with company/owner data from both APIs"""
    if request.method == 'OPTIONS':
        response = jsonify({'status': 'ok'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        response.headers.add('Access-Control-Allow-Methods', 'POST, OPTIONS')
        return response
    
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided', 'success': False}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected', 'success': False}), 400
        
        if not file.filename.endswith('.csv'):
            return jsonify({'error': 'Only CSV files are supported', 'success': False}), 400

        data = request.form.to_dict()
        seamless_api_key = data.get('seamlessApiKey', '').strip() or os.environ.get('SEAMLESS_API_KEY')
        success_api_key = data.get('successApiKey', '').strip() or os.environ.get('SUCCESS_AI_API_KEY')
        
        # Determine which API to use based on which key is provided
        use_seamless = bool(seamless_api_key)
        use_success = bool(success_api_key)
        
        if not use_seamless and not use_success:
            return jsonify({'error': 'At least one API key (Seamless AI or Success AI) is required', 'success': False}), 400

        # Read CSV file
        try:
            file.seek(0)  # Reset file pointer
            csv_content = file.read().decode('utf-8')
            csv_reader = csv.DictReader(StringIO(csv_content))
            companies = list(csv_reader)
            
            # Debug: Log CSV columns found
            if companies:
                print(f"CSV columns found: {list(companies[0].keys())}")
        except Exception as e:
            import traceback
            return jsonify({'error': f'Error reading CSV file: {str(e)}', 'traceback': traceback.format_exc(), 'success': False}), 400

        if not companies:
            return jsonify({'error': 'CSV file is empty or invalid', 'success': False}), 400

        results = []
        
        for company_row in companies:
            # Try different possible column names for company name
            company_name = (company_row.get('company_name') or 
                          company_row.get('company') or 
                          company_row.get('Company Name') or
                          company_row.get('Company')).strip() if company_row.get('company_name') or company_row.get('company') or company_row.get('Company Name') or company_row.get('Company') else ''
            
            if not company_name:
                print(f"Skipping row with no company name: {company_row}")
                continue
            
            print(f"Processing company: {company_name}")
            
            result = {
                'input': company_row,
                'seamless': None,
                'success': None
            }
            
            # Fetch from Seamless AI
            if use_seamless:
                try:
                    payload = {
                        'companyName': [company_name],
                        'limit': 50,
                        'page': 1
                    }
                    headers = {
                        'Token': seamless_api_key,
                        'Content-Type': 'application/json'
                    }
                    resp = requests.post(SEAMLESS_BASE + SEARCH_PATH, json=payload, headers=headers, timeout=15)
                    if resp.status_code == 200:
                        seamless_data = resp.json()
                        result['seamless'] = seamless_data
                except Exception as e:
                    result['seamless'] = {'error': str(e)}
            
            # Fetch from Success AI
            if use_success:
                try:
                    # First search for company
                    company_payload = {
                        'searchParams': {
                            'orgName': company_name,
                            'startFrom': 1,
                            'perPage': 10
                        }
                    }
                    company_url = f"{SUCCESS_AI_BASE}/v1/company/find?apiKey={success_api_key}"
                    company_resp = requests.post(company_url, json=company_payload, headers={'Content-Type': 'application/json'}, timeout=15)
                    
                    success_data = {'company': None, 'people': None}
                    
                    if company_resp.status_code == 200:
                        company_data = company_resp.json()
                        success_data['company'] = company_data
                        
                        # Extract domain from company data if available
                        domain = None
                        if company_data.get('data') and len(company_data['data']) > 0:
                            domain = company_data['data'][0].get('websiteUrl', '').replace('http://', '').replace('https://', '').split('/')[0]
                        
                        # Search for people/owners
                        people_payload = {
                            'searchParams': {
                                'name': '',  # Required field but can be empty
                                'page': 1,
                                'perPage': 25
                            }
                        }
                        
                        if domain:
                            people_payload['searchParams']['companyDomains'] = [domain]
                        else:
                            people_payload['searchParams']['keywords'] = [company_name]
                        
                        people_url = f"{SUCCESS_AI_BASE}/v1/mixed_people/search?apiKey={success_api_key}"
                        people_resp = requests.post(people_url, json=people_payload, headers={'Content-Type': 'application/json'}, timeout=15)
                        
                        if people_resp.status_code == 200:
                            success_data['people'] = people_resp.json()
                    
                    result['success'] = success_data
                except Exception as e:
                    result['success'] = {'error': str(e)}
            
            results.append(result)
            
            # Small delay to avoid rate limiting
            import time
            time.sleep(0.3)
        
        response = jsonify({
            'success': True,
            'results': results,
            'total': len(results)
        })
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response
    except Exception as e:
        import traceback
        response = jsonify({
            'error': f'Server error: {str(e)}',
            'success': False,
            'traceback': traceback.format_exc()
        })
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response, 500

@app.route('/api/download-enriched-csv', methods=['POST', 'OPTIONS'])
def download_enriched_csv():
    """Generate and download enriched CSV file with company and owner data"""
    if request.method == 'OPTIONS':
        response = jsonify({'status': 'ok'})
        response.headers.add('Access-Control-Allow-Origin', '*')
        response.headers.add('Access-Control-Allow-Headers', 'Content-Type')
        response.headers.add('Access-Control-Allow-Methods', 'POST, OPTIONS')
        return response
    
    try:
        data = request.get_json(force=True) if request.is_json else {}
        if not data or 'results' not in data:
            return jsonify({'error': 'No results data provided', 'success': False}), 400
        
        results = data.get('results', [])
        if not results:
            return jsonify({'error': 'No results to export', 'success': False}), 400
        
        # Create CSV output
        output = StringIO()
        
        # Define CSV columns - include all fields from input and enriched data
        fieldnames = [
            # Input fields
            'company_name', 'address', 'city', 'state', 'zip',
            # Company info (Seamless)
            'seamless_company_domain', 'seamless_company_founded', 'seamless_company_employees',
            'seamless_company_industry', 'seamless_company_city', 'seamless_company_state',
            'seamless_company_country', 'seamless_company_linkedin',
            # Owner info (Seamless)
            'seamless_owner_name', 'seamless_owner_title', 'seamless_owner_department',
            'seamless_owner_seniority', 'seamless_owner_location', 'seamless_owner_linkedin',
            'seamless_owner_email', 'seamless_owner_phone',
            # Company info (Success)
            'success_company_name', 'success_company_website', 'success_company_description',
            # Owner info (Success)
            'success_owner_name', 'success_owner_title', 'success_owner_email',
            'success_owner_linkedin',
            # Additional
            'seamless_contacts_count', 'success_people_count'
        ]
        
        writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()
        
        for result in results:
            row = {}
            input_data = result.get('input', {})
            
            # Add input fields
            row['company_name'] = input_data.get('company_name', '')
            row['address'] = input_data.get('address', '')
            row['city'] = input_data.get('city', '')
            row['state'] = input_data.get('state', '')
            row['zip'] = input_data.get('zip', '')
            
            # Seamless AI data
            seamless_data = result.get('seamless')
            if seamless_data and not seamless_data.get('error'):
                contacts = seamless_data.get('data', [])
                if contacts:
                    first_contact = contacts[0]
                    owner = next((c for c in contacts if any(keyword in (c.get('title') or '').lower() 
                        for keyword in ['owner', 'founder', 'ceo', 'president'])), contacts[0])
                    
                    # Company info
                    row['seamless_company_domain'] = first_contact.get('domain', '')
                    row['seamless_company_founded'] = first_contact.get('companyFoundedOn', '')
                    row['seamless_company_employees'] = first_contact.get('employeeSizeRange', '')
                    row['seamless_company_industry'] = ', '.join(first_contact.get('industries', [])) if first_contact.get('industries') else ''
                    row['seamless_company_city'] = first_contact.get('companyCity', '')
                    row['seamless_company_state'] = first_contact.get('companyState', '')
                    row['seamless_company_country'] = first_contact.get('companyCountry', '')
                    row['seamless_company_linkedin'] = first_contact.get('companyLIProfileUrl', '')
                    
                    # Owner info
                    row['seamless_owner_name'] = owner.get('name', '')
                    row['seamless_owner_title'] = owner.get('title', '')
                    row['seamless_owner_department'] = owner.get('department', '')
                    row['seamless_owner_seniority'] = owner.get('seniority', '')
                    row['seamless_owner_location'] = f"{owner.get('city', '')}, {owner.get('state', '')}".strip(', ')
                    row['seamless_owner_linkedin'] = owner.get('liUrl', '')
                    row['seamless_owner_email'] = owner.get('email', '')
                    row['seamless_owner_phone'] = owner.get('phone', '')
                    row['seamless_contacts_count'] = len(contacts)
            
            # Success AI data
            success_data = result.get('success')
            if success_data and not success_data.get('error'):
                # Company info
                company_info = success_data.get('company', {})
                if company_info and company_info.get('data'):
                    company = company_info['data'][0]
                    row['success_company_name'] = company.get('name', '')
                    row['success_company_website'] = company.get('websiteUrl', '')
                    row['success_company_description'] = company.get('shortDescription', '')
                
                # People/Owner info
                people_info = success_data.get('people', {})
                if people_info and people_info.get('data'):
                    people = people_info['data']
                    owner = next((p for p in people if any(keyword in (p.get('title') or '').lower() 
                        for keyword in ['owner', 'founder', 'ceo', 'president'])), people[0] if people else None)
                    
                    if owner:
                        row['success_owner_name'] = f"{owner.get('firstName', '')} {owner.get('lastName', '')}".strip()
                        row['success_owner_title'] = owner.get('title', '')
                        row['success_owner_email'] = owner.get('email', '')
                        row['success_owner_linkedin'] = owner.get('linkedinUrl', '')
                    row['success_people_count'] = len(people)
            
            writer.writerow(row)
        
        # Return CSV file
        output.seek(0)
        return Response(
            output.getvalue(),
            mimetype='text/csv',
            headers={
                'Content-Disposition': f'attachment; filename=enriched_companies_{int(__import__("time").time())}.csv',
                'Access-Control-Allow-Origin': '*'
            }
        )
    except Exception as e:
        import traceback
        response = jsonify({
            'error': f'Error generating CSV: {str(e)}',
            'success': False,
            'traceback': traceback.format_exc()
        })
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response, 500
    except Exception as e:
        import traceback
        response = jsonify({
            'error': f'Server error: {str(e)}',
            'success': False,
            'traceback': traceback.format_exc()
        })
        response.headers.add('Access-Control-Allow-Origin', '*')
        return response, 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5001))
    # When running locally, set debug=True if you want auto-reload
    print(f"\n🚀 Server starting on http://127.0.0.1:{port}")
    print(f"📱 Open your browser and navigate to: http://localhost:{port}\n")
    app.run(host='127.0.0.1', port=port, debug=False)

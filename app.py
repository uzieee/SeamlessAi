from flask import Flask, request, jsonify, send_from_directory, send_file, Response
import os
import requests
from pathlib import Path
from bulk_lead_operations import BulkLeadOperations
import tempfile
import csv
import json
from io import StringIO

app = Flask(__name__, static_folder='')  # serve index.html from project root

SEAMLESS_BASE = 'https://api.seamless.ai/api/client/v1'
SEARCH_PATH = '/search/contacts'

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

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    # When running locally, set debug=True if you want auto-reload
    app.run(host='127.0.0.1', port=port)

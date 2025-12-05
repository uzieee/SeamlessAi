from flask import Flask, request, jsonify, send_from_directory
import os
import requests
from pathlib import Path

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

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    # When running locally, set debug=True if you want auto-reload
    app.run(host='127.0.0.1', port=port)

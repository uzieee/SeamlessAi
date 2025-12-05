# Seamless.ai Company Research (Local)

This repository contains a simple frontend and a small Flask proxy to query the Seamless.ai `search/contacts` endpoint without running into CORS issues.

Why the proxy?
- The Seamless.ai API does not allow browser cross-origin requests, so the browser will show "Failed to fetch" or CORS errors.
- A local proxy forwards requests from the frontend and attaches the `Token` header securely on the server side.

Quick start

1. (Optional) Create a virtualenv and activate it:

```bash
python3 -m venv venv
source venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. (Optional) Set your API key as an environment variable so you don't have to paste it every time:

```bash
export SEAMLESS_API_KEY="YOUR_API_KEY_HERE"
```

4. Run the proxy server (serves the frontend and API):

```bash
python3 app.py
```

5. Open your browser at: http://127.0.0.1:5000

Usage notes
- You can either paste your API key into the frontend field (it will be sent only to the local proxy) or set `SEAMLESS_API_KEY` in your environment.
- The frontend will POST to `/api/search` and receive the raw response from Seamless.ai, which it renders.

Security note
- Do not commit your API key into source control. If you previously shared your key publicly, rotate it in the Seamless.ai dashboard.

If you want, I can also add a small `.env` loader, or make the proxy store the key securely in a config file (not recommended).
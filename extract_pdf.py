#!/usr/bin/env python3
import PyPDF2
import sys

pdf_path = "/Users/user/SeamlessAi/API Reference _ Seamless.pdf"

try:
    with open(pdf_path, 'rb') as file:
        pdf_reader = PyPDF2.PdfReader(file)
        print(f"Total pages: {len(pdf_reader.pages)}\n")
        
        # Extract all text
        all_text = ""
        for i, page in enumerate(pdf_reader.pages):
            text = page.extract_text()
            all_text += f"\n\n--- PAGE {i+1} ---\n{text}"
        
        # Print and search for API endpoints
        print(all_text)
        
        # Search for key terms
        if "https://" in all_text:
            print("\n\n✅ FOUND URLs IN PDF:")
            for line in all_text.split('\n'):
                if "https://" in line or "http://" in line or "api" in line.lower():
                    print(f"  {line.strip()}")
        
except ImportError:
    print("PyPDF2 not installed. Installing...")
    import subprocess
    subprocess.run(["pip3", "install", "PyPDF2", "--quiet"])
    print("Please run the script again.")
except Exception as e:
    print(f"Error: {e}")

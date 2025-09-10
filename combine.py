from flask import Flask, request, jsonify, render_template_string
import requests
import re
import time
import uuid
import json
from datetime import datetime
import sys
import threading

app = Flask(__name__)

# SignalHire API Configuration (from memory)
API_KEY = "202.N4XSGBEMLI0NkTwJMoZ9F0flZPP7"
BASE_URL_SEARCH = "https://www.signalhire.com/api/v1/candidate/search"

headers = {
    "apikey": API_KEY,
    "Accept": "application/json",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0",
    "X-Requested-With": "XMLHttpRequest"
}

# Store for tracking requests
results_store = {}

# Fast LinkedIn Contact Extractor HTML Interface
FAST_EXTRACTOR_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Fast LinkedIn Contact Extractor</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css">
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Inter', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            color: #333;
            padding: 20px;
        }
        
        .container {
            max-width: 600px;
            margin: 0 auto;
        }
        
        .header {
            text-align: center;
            margin-bottom: 30px;
            color: white;
        }
        
        .header h1 {
            font-size: 2.5rem;
            font-weight: 700;
            margin-bottom: 10px;
        }
        
        .header p {
            font-size: 1.1rem;
            opacity: 0.9;
        }
        
        .extractor-card {
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 40px rgba(0, 0, 0, 0.1);
            overflow: hidden;
            margin-bottom: 20px;
        }
        
        .card-body {
            padding: 40px;
        }
        
        .form-group {
            margin-bottom: 25px;
        }
        
        .form-group label {
            display: block;
            font-weight: 600;
            margin-bottom: 8px;
            color: #333;
        }
        
        .form-group input {
            width: 100%;
            padding: 15px;
            border: 2px solid #e1e5e9;
            border-radius: 10px;
            font-size: 16px;
            transition: border-color 0.3s ease;
        }
        
        .form-group input:focus {
            outline: none;
            border-color: #4CAF50;
        }
        
        .btn {
            width: 100%;
            padding: 15px;
            background: linear-gradient(135deg, #4CAF50, #45a049);
            color: white;
            border: none;
            border-radius: 10px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 10px;
        }
        
        .btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 10px 20px rgba(76, 175, 80, 0.3);
        }
        
        .btn:disabled {
            background: #ccc;
            cursor: not-allowed;
            transform: none;
        }
        
        .info-box {
            background: #e7f3ff;
            border: 1px solid #b3d9ff;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 25px;
        }
        
        .info-box h3 {
            color: #0066cc;
            margin-bottom: 10px;
        }
        
        .info-box ul {
            margin-left: 20px;
        }
        
        .info-box li {
            margin-bottom: 5px;
        }
        
        .results-container {
            margin-top: 30px;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 10px;
            display: none;
        }
        
        .loading {
            text-align: center;
            padding: 20px;
        }
        
        .spinner {
            border: 3px solid #f3f3f3;
            border-top: 3px solid #4CAF50;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
            margin: 0 auto 15px;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        .contact-result {
            background: white;
            border-radius: 10px;
            padding: 20px;
            margin-top: 15px;
            border-left: 4px solid #4CAF50;
        }
        
        .contact-result h3 {
            color: #4CAF50;
            margin-bottom: 15px;
        }
        
        .contact-item {
            display: flex;
            margin-bottom: 10px;
        }
        
        .contact-item strong {
            width: 100px;
            color: #666;
        }
        
        .error-message {
            background: #ffebee;
            border: 1px solid #ffcdd2;
            color: #c62828;
            padding: 15px;
            border-radius: 10px;
            margin-top: 15px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1><i class="fas fa-lightning-bolt"></i> Fast LinkedIn Contact Extractor</h1>
            <p>Get contact details from LinkedIn profiles in seconds</p>
        </div>
        
        <div class="extractor-card">
            <div class="card-body">
                <div class="info-box">
                    <h3><i class="fas fa-info-circle"></i> How it works:</h3>
                    <ul>
                        <li>Enter any LinkedIn profile URL</li>
                        <li>Click "Extract Contact Details"</li>
                        <li>Get name, email, phone, position & company instantly</li>
                        <li>Results appear automatically (30-60 seconds)</li>
                    </ul>
                </div>
                
                <form id="extractForm">
                    <div class="form-group">
                        <label for="linkedin_url"><i class="fab fa-linkedin"></i> LinkedIn Profile URL</label>
                        <input type="url" id="linkedin_url" name="linkedin_url" 
                               placeholder="https://www.linkedin.com/in/username" required>
                    </div>
                    
                    <button type="submit" class="btn" id="extractBtn">
                        <i class="fas fa-search"></i> Extract Contact Details
                    </button>
                </form>
                
                <div id="resultsContainer" class="results-container">
                    <div id="loadingDiv" class="loading">
                        <div class="spinner"></div>
                        <p>Processing LinkedIn profile...</p>
                        <small>This usually takes 30-60 seconds</small>
                    </div>
                    
                    <div id="contactResult" class="contact-result" style="display: none;">
                        <h3><i class="fas fa-user-check"></i> Contact Details Extracted</h3>
                        <div id="contactDetails"></div>
                    </div>
                    
                    <div id="errorResult" class="error-message" style="display: none;">
                        <strong><i class="fas fa-exclamation-triangle"></i> Error:</strong>
                        <span id="errorMessage"></span>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        let pollInterval;
        let requestId;
        
        document.getElementById('extractForm').addEventListener('submit', async function(e) {
            e.preventDefault();
            
            const linkedinUrl = document.getElementById('linkedin_url').value;
            const extractBtn = document.getElementById('extractBtn');
            const resultsContainer = document.getElementById('resultsContainer');
            const loadingDiv = document.getElementById('loadingDiv');
            const contactResult = document.getElementById('contactResult');
            const errorResult = document.getElementById('errorResult');
            
            // Reset UI
            extractBtn.disabled = true;
            extractBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
            resultsContainer.style.display = 'block';
            loadingDiv.style.display = 'block';
            contactResult.style.display = 'none';
            errorResult.style.display = 'none';
            
            try {
                console.log('Submitting LinkedIn URL:', linkedinUrl);
                
                // Submit LinkedIn URL
                const response = await fetch('/fast-extract', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ linkedin_url: linkedinUrl })
                });
                
                const data = await response.json();
                console.log('Submission response:', data);
                
                if (response.ok) {
                    requestId = data.request_id;
                    console.log('Got request ID:', requestId);
                    
                    let pollCount = 0;
                    const maxPolls = 36; // 3 minutes with 5-second intervals
                    
                    // Start polling for results
                    pollInterval = setInterval(async () => {
                        pollCount++;
                        console.log(`Polling attempt ${pollCount}/${maxPolls} for request ${requestId}`);
                        
                        try {
                            const resultResponse = await fetch(`/fast-result/${requestId}`);
                            const resultData = await resultResponse.json();
                            
                            console.log('Poll response:', resultData);
                            
                            if (resultResponse.ok && resultData.status === 'completed') {
                                // Success - display results
                                console.log('Success! Got results:', resultData);
                                clearInterval(pollInterval);
                                displayResults(resultData);
                            } else if (resultData.status === 'failed') {
                                // Failed
                                console.log('Extraction failed:', resultData);
                                clearInterval(pollInterval);
                                showError('Contact extraction failed: ' + (resultData.error || 'Unknown error'));
                            } else if (pollCount >= maxPolls) {
                                // Timeout
                                clearInterval(pollInterval);
                                showError('Timeout: Results took too long. Check the webhook manually: ' + (resultData.webhook_check_url || ''));
                            }
                            // Continue polling if still processing
                        } catch (error) {
                            console.error('Polling error:', error);
                            if (pollCount >= maxPolls) {
                                clearInterval(pollInterval);
                                showError('Polling failed after maximum attempts.');
                            }
                        }
                    }, 5000); // Poll every 5 seconds
                    
                } else {
                    console.error('Submission failed:', data);
                    showError(data.error || 'Failed to submit LinkedIn URL');
                }
                
            } catch (error) {
                console.error('Network error:', error);
                showError('Network error: ' + error.message);
            }
        });
        
        function displayResults(data) {
            const extractBtn = document.getElementById('extractBtn');
            const loadingDiv = document.getElementById('loadingDiv');
            const contactResult = document.getElementById('contactResult');
            const contactDetails = document.getElementById('contactDetails');
            
            extractBtn.disabled = false;
            extractBtn.innerHTML = '<i class="fas fa-search"></i> Extract Contact Details';
            loadingDiv.style.display = 'none';
            contactResult.style.display = 'block';
            
            // Format all phone numbers
            let phoneDisplay = 'Not found';
            if (data.AllPhones && data.AllPhones.length > 0) {
                phoneDisplay = data.AllPhones.join(', ');
            } else if (data.Phone && data.Phone !== 'Not found') {
                phoneDisplay = data.Phone;
            }
            
            // Format all emails
            let emailDisplay = 'Not found';
            if (data.AllEmails && data.AllEmails.length > 0) {
                emailDisplay = data.AllEmails.join(', ');
            } else if (data.Email && data.Email !== 'Not found') {
                emailDisplay = data.Email;
            }
            
            contactDetails.innerHTML = `
                <div class="contact-item"><strong>Name:</strong> ${data.FullName || 'Not found'}</div>
                <div class="contact-item"><strong>Position:</strong> ${data.Position || 'Not found'}</div>
                <div class="contact-item"><strong>Company:</strong> ${data.Company || 'Not found'}</div>
                <div class="contact-item"><strong>Location:</strong> ${data.Location || 'Not found'}</div>
                <div class="contact-item"><strong>Phone(s):</strong> ${phoneDisplay}</div>
                <div class="contact-item"><strong>Email(s):</strong> ${emailDisplay}</div>
            `;
        }
        
        function showError(message) {
            const extractBtn = document.getElementById('extractBtn');
            const loadingDiv = document.getElementById('loadingDiv');
            const errorResult = document.getElementById('errorResult');
            const errorMessage = document.getElementById('errorMessage');
            
            extractBtn.disabled = false;
            extractBtn.innerHTML = '<i class="fas fa-search"></i> Extract Contact Details';
            loadingDiv.style.display = 'none';
            errorResult.style.display = 'block';
            errorMessage.textContent = message;
        }
    </script>
</body>
</html>
"""

def validate_linkedin_url(url):
    """Validate and clean LinkedIn URL"""
    if not url:
        return None
    
    url = url.strip()
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    
    # LinkedIn URL patterns
    linkedin_patterns = [
        r'https?://(?:www\.)?linkedin\.com/in/[^/\s]+/?',
        r'https?://(?:[a-z]{2}\.)?linkedin\.com/in/[^/\s]+/?',
        r'https?://linkedin\.com/in/[^/\s]+/?'
    ]
    
    for pattern in linkedin_patterns:
        if re.match(pattern, url, re.IGNORECASE):
            return url
    
    if 'linkedin.com/in/' in url.lower():
        return url
    
    return None

def create_webhook_url():
    """Create a webhook.site URL for callbacks"""
    try:
        webhook_resp = requests.post('https://webhook.site/token', timeout=10)
        if webhook_resp.status_code == 201:
            webhook_data = webhook_resp.json()
            webhook_uuid = webhook_data['uuid']
            callback_url = f"https://webhook.site/{webhook_uuid}"
            return callback_url, webhook_uuid
        return None, None
    except Exception as e:
        print(f"[ERROR] Failed to create webhook: {str(e)}")
        return None, None

def submit_to_signalhire(linkedin_url):
    """Submit LinkedIn URL to SignalHire API"""
    try:
        clean_url = re.sub(r'\?.*$', '', linkedin_url)
        callback_url, webhook_uuid = create_webhook_url()
        
        if not callback_url:
            return None, None, "Failed to create webhook URL"
        
        payload = {
            "items": [clean_url],
            "callbackUrl": callback_url
        }
        
        print(f"[API] Submitting to SignalHire: {clean_url}")
        print(f"[API] Webhook UUID: {webhook_uuid}")
        print(f"[API] Callback URL: {callback_url}")
        
        resp = requests.post(BASE_URL_SEARCH, headers=headers, json=payload, timeout=60)
        
        print(f"[API] Response Status: {resp.status_code}")
        print(f"[API] Response Text: {resp.text}")
        
        if resp.status_code != 201:
            return None, None, f"SignalHire API error: {resp.status_code} - {resp.text}"
        
        data = resp.json()
        request_id = data.get("requestId")
        
        if not request_id:
            return None, None, "No request ID returned from SignalHire"
        
        print(f"[SUCCESS] Request submitted! ID: {request_id}")
        return request_id, webhook_uuid, None
        
    except Exception as e:
        print(f"[ERROR] Submission exception: {str(e)}")
        return None, None, f"Submission error: {str(e)}"

def fetch_webhook_result(webhook_uuid):
    """Fetch results from webhook.site"""
    try:
        webhook_api_url = f"https://webhook.site/token/{webhook_uuid}/requests"
        resp = requests.get(webhook_api_url, timeout=30)
        
        if resp.status_code == 200:
            data = resp.json()
            
            if 'data' in data and data['data']:
                for request_data in data['data']:
                    if request_data.get('method') == 'POST' and 'content' in request_data:
                        try:
                            callback_content = request_data['content']
                            if isinstance(callback_content, str):
                                callback_data = json.loads(callback_content)
                            else:
                                callback_data = callback_content
                            
                            return callback_data
                        except Exception as e:
                            print(f"[ERROR] Parsing callback: {str(e)}")
                            continue
        
        return None
    except Exception as e:
        print(f"[ERROR] Fetching webhook: {str(e)}")
        return None

def parse_signalhire_callback(callback_data):
    """Parse SignalHire callback data and extract contact details"""
    try:
        if isinstance(callback_data, list):
            for item in callback_data:
                status = item.get('status', 'unknown')
                
                if status == 'success' and 'candidate' in item:
                    candidate = item['candidate']
                    full_name = candidate.get('fullName', '')
                    
                    # Extract contact information
                    emails = []
                    phones = []
                    
                    if 'contacts' in candidate:
                        for contact in candidate['contacts']:
                            contact_type = contact.get('type', '')
                            contact_value = contact.get('value', '')
                            if contact_type == 'email':
                                emails.append(contact_value)
                            elif contact_type == 'phone':
                                phones.append(contact_value)
                    
                    # Extract current position and company
                    position = ''
                    company = ''
                    for exp in candidate.get('experience', []):
                        if exp.get('current', False):
                            position = exp.get('position', '')
                            company = exp.get('company', '')
                            break
                    
                    # Extract location
                    location = ''
                    if candidate.get('locations'):
                        location = candidate['locations'][0].get('name', '')
                    
                    # Split full name
                    name_parts = full_name.split(' ', 1)
                    first_name = name_parts[0] if name_parts else ''
                    last_name = name_parts[1] if len(name_parts) > 1 else ''
                    
                    result = {
                        'status': 'completed',
                        'FirstName': first_name,
                        'LastName': last_name,
                        'FullName': full_name,
                        'Position': position,
                        'Company': company,
                        'Location': location,
                        'Phone': phones[0] if phones else 'Not found',
                        'Email': emails[0] if emails else 'Not found',
                        'AllPhones': phones,
                        'AllEmails': emails,
                        'LinkedIn': candidate.get('linkedinUrl', ''),
                        'ProcessedAt': datetime.now().isoformat()
                    }
                    
                    return result
                elif status == 'failed':
                    return {'status': 'failed', 'error': item.get('error', 'Unknown error')}
        
        return None
    except Exception as e:
        print(f"[ERROR] Parsing callback: {str(e)}")
        return None

@app.route("/")
def home():
    """Main interface for fast LinkedIn contact extraction"""
    return render_template_string(FAST_EXTRACTOR_HTML)

@app.route("/fast-extract", methods=["POST"])
def fast_extract():
    """Fast LinkedIn contact extraction endpoint"""
    try:
        data = request.get_json()
        linkedin_url = data.get("linkedin_url")
        
        print(f"[REQUEST] Received LinkedIn URL: {linkedin_url}")
        
        if not linkedin_url:
            return jsonify({"error": "No LinkedIn URL provided"}), 400
        
        validated_url = validate_linkedin_url(linkedin_url)
        if not validated_url:
            return jsonify({"error": "Invalid LinkedIn URL format"}), 400
        
        print(f"[VALIDATION] Validated URL: {validated_url}")
        
        request_id, webhook_uuid, error = submit_to_signalhire(validated_url)
        
        if error:
            print(f"[ERROR] Submission failed: {error}")
            return jsonify({"error": error}), 500
        
        # Store request info with both string and int keys for compatibility
        request_info = {
            "status": "processing",
            "linkedin_url": validated_url,
            "webhook_uuid": webhook_uuid,
            "created_at": datetime.now().isoformat()
        }
        
        results_store[str(request_id)] = request_info
        results_store[request_id] = request_info  # Store both string and int versions
        
        print(f"[STORAGE] Stored request info for ID: {request_id} (both str and int)")
        print(f"[STORAGE] Current store keys: {list(results_store.keys())}")
        
        return jsonify({
            "message": "LinkedIn URL submitted successfully",
            "request_id": str(request_id),
            "status": "processing",
            "estimated_time": "30-60 seconds",
            "webhook_check": f"https://webhook.site/#!/{webhook_uuid}"
        })
        
    except Exception as e:
        print(f"[ERROR] Fast extract exception: {str(e)}")
        return jsonify({"error": f"Extraction failed: {str(e)}"}), 500

@app.route("/fast-result/<request_id>")
def fast_result(request_id):
    """Get fast extraction results"""
    try:
        print(f"[DEBUG] Looking for request_id: {request_id}")
        print(f"[DEBUG] Available request IDs: {list(results_store.keys())}")
        
        request_info = results_store.get(request_id)
        
        if not request_info:
            print(f"[ERROR] Request ID {request_id} not found in store")
            return jsonify({
                "error": "Request ID not found", 
                "request_id": request_id,
                "status": "processing",
                "message": "Still processing, please wait..."
            }), 202
        
        webhook_uuid = request_info.get("webhook_uuid")
        if not webhook_uuid:
            print(f"[ERROR] No webhook UUID for request {request_id}")
            return jsonify({"error": "No webhook UUID found"}), 500
        
        print(f"[INFO] Checking webhook {webhook_uuid} for results...")
        
        # Fetch fresh results from webhook
        callback_data = fetch_webhook_result(webhook_uuid)
        
        if callback_data:
            print(f"[SUCCESS] Found callback data: {type(callback_data)}")
            parsed_result = parse_signalhire_callback(callback_data)
            if parsed_result:
                # Update stored result
                results_store[request_id].update(parsed_result)
                
                # Print to terminal for immediate visibility
                if parsed_result.get('status') == 'completed':
                    print('='*60)
                    print('CONTACT DETAILS EXTRACTED')
                    print('='*60)
                    print(f'Name: {parsed_result.get("FullName", "Not found")}')
                    print(f'Position: {parsed_result.get("Position", "Not found")}')
                    print(f'Company: {parsed_result.get("Company", "Not found")}')
                    print(f'Location: {parsed_result.get("Location", "Not found")}')
                    # Display all phone numbers
                    all_phones = parsed_result.get('AllPhones', [])
                    if all_phones:
                        print(f'Phone(s): {", ".join(all_phones)}')
                    else:
                        print(f'Phone: {parsed_result.get("Phone", "Not found")}')
                    
                    # Display all emails
                    all_emails = parsed_result.get('AllEmails', [])
                    if all_emails:
                        print(f'Email(s): {", ".join(all_emails)}')
                    else:
                        print(f'Email: {parsed_result.get("Email", "Not found")}')
                    print('='*60)
                
                return jsonify(parsed_result)
            else:
                print("[WARNING] Could not parse callback data")
        else:
            print("[INFO] No callback data found yet")
        
        # Still processing
        return jsonify({
            "status": "processing",
            "message": "Results not ready yet",
            "webhook_check_url": f"https://webhook.site/#!/{webhook_uuid}"
        }), 202
        
    except Exception as e:
        print(f"[ERROR] Exception in fast_result: {str(e)}")
        return jsonify({"error": f"Failed to get results: {str(e)}"}), 500

def quick_extract_linkedin(linkedin_url):
    """Command-line function for quick LinkedIn contact extraction"""
    try:
        print("="*60)
        print("FAST LINKEDIN CONTACT EXTRACTOR")
        print("="*60)
        print(f"Processing: {linkedin_url}")
        print()
        
        validated_url = validate_linkedin_url(linkedin_url)
        if not validated_url:
            print("[ERROR] Invalid LinkedIn URL format")
            return False
        
        request_id, webhook_uuid, error = submit_to_signalhire(validated_url)
        
        if error:
            print(f"[ERROR] {error}")
            return False
        
        print(f"[INFO] Request ID: {request_id}")
        print(f"[INFO] Webhook: https://webhook.site/#!/{webhook_uuid}")
        print("[INFO] Waiting for results (max 2 minutes)...")
        print()
        
        # Poll for results
        max_attempts = 24  # 2 minutes with 5-second intervals
        for attempt in range(max_attempts):
            print(f"[POLLING] Attempt {attempt + 1}/{max_attempts}")
            
            callback_data = fetch_webhook_result(webhook_uuid)
            
            if callback_data:
                parsed_result = parse_signalhire_callback(callback_data)
                
                if parsed_result:
                    if parsed_result.get('status') == 'completed':
                        print()
                        print('='*60)
                        print('CONTACT DETAILS EXTRACTED')
                        print('='*60)
                        print(f'Name: {parsed_result.get("FullName", "Not found")}')
                        print(f'Position: {parsed_result.get("Position", "Not found")}')
                        print(f'Company: {parsed_result.get("Company", "Not found")}')
                        print(f'Location: {parsed_result.get("Location", "Not found")}')
                        # Display all phone numbers
                        all_phones = parsed_result.get('AllPhones', [])
                        if all_phones:
                            print(f'Phone(s): {", ".join(all_phones)}')
                        else:
                            print(f'Phone: {parsed_result.get("Phone", "Not found")}')
                        
                        # Display all emails
                        all_emails = parsed_result.get('AllEmails', [])
                        if all_emails:
                            print(f'Email(s): {", ".join(all_emails)}')
                        else:
                            print(f'Email: {parsed_result.get("Email", "Not found")}')
                        print(f'LinkedIn: {validated_url}')
                        print('='*60)
                        print(f'Extracted at: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
                        print('='*60)
                        return True
                    elif parsed_result.get('status') == 'failed':
                        print(f"[ERROR] Extraction failed: {parsed_result.get('error', 'Unknown error')}")
                        return False
            
            if attempt < max_attempts - 1:
                time.sleep(5)  # Wait 5 seconds between attempts
        
        print()
        print("[TIMEOUT] No results received within 2 minutes")
        print(f"[INFO] Manual check: https://webhook.site/#!/{webhook_uuid}")
        return False
        
    except Exception as e:
        print(f"[ERROR] Quick extraction failed: {str(e)}")
        return False

if __name__ == '__main__':
    # Check if LinkedIn URL provided as command line argument
    if len(sys.argv) > 1:
        linkedin_url = sys.argv[1]
        quick_extract_linkedin(linkedin_url)
    else:
        # Start Flask server
        print("="*60)
        print("FAST LINKEDIN CONTACT EXTRACTOR")
        print("="*60)
        print(f"[INFO] Using SignalHire API key: {API_KEY[:10]}...")
        print("[INFO] Server starting on http://127.0.0.1:5000")
        print()
        print("[USAGE OPTIONS]")
        print("1. Web Interface: Visit http://127.0.0.1:5000")
        print("2. Command Line: python combine.py <linkedin_url>")
        print("3. Production: venv/bin/gunicorn --bind 0.0.0.0:3004 combine:app")
        print()
        print("[ENDPOINTS]")
        print("  - GET /: Fast extraction web interface")
        print("  - POST /fast-extract: Submit LinkedIn URL")
        print("  - GET /fast-result/<request_id>: Get extraction results")
        print("="*60)
        
        # For production deployment with gunicorn
        if __name__ != '__main__':
            # This will be used when running with gunicorn
            pass
        else:
            app.run(debug=True, host='0.0.0.0', port=5000)

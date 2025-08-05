import os
import time
import datetime
import json
from flask import Flask, request, jsonify, render_template_string
from pymongo import MongoClient
from dotenv import load_dotenv
from bson.objectid import ObjectId
from flask_cors import CORS

# README: Combined Court-Data Fetcher (Single File)
# ------------------------------------------------
# This single Python file serves both the frontend and the backend.
# The HTML content is embedded as a multi-line string. When you run this
# file, it starts a local web server, which you can access via your browser.
#
# To run this file:
# 1. Ensure you have Python installed.
# 2. Install Flask and other dependencies:
#    pip install Flask pymongo python-dotenv flask-cors
# 3. Save this code as `app.py`.
# 4. Open your terminal or command prompt, navigate to the directory where you
#    saved the file, and run:
#    python app.py
# 5. Open your web browser and go to `http://127.0.0.1:5000` to see the application.

# --- Flask App Initialization ---
app = Flask(__name__)
CORS(app)
load_dotenv()

# --- MongoDB Connection Setup (Mocked) ---
# In a real-world scenario, you would connect to a live MongoDB instance here.
# For this demonstration, we are using a simple in-memory list to simulate
# the database, as we cannot connect to a real database in this environment.
try:
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
    DB_NAME = os.getenv("DB_NAME", "court_data")
    COLLECTION_NAME = os.getenv("COLLECTION_NAME", "query_logs")
    
    # Mocking the database for this environment
    mock_db = []
    print(f"Successfully connected to mock MongoDB at {MONGO_URI} and using database '{DB_NAME}'")
except Exception as e:
    print(f"Error connecting to MongoDB: {e}. All data logging will be in-memory (mocked).")
    mock_db = []

# --- HTML Content for the Frontend ---
# This multi-line string contains the entire HTML, CSS, and JavaScript.
# Note that the fetch URLs are updated to point to the local Flask server.
HTML_CONTENT = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Court Data Dashboard</title>
    <!-- Tailwind CSS CDN -->
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
        body {
            font-family: 'Inter', sans-serif;
            background-color: #f3f4f6;
        }
        .container {
            max-width: 800px;
        }
        .card {
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
        }
    </style>
</head>
<body class="bg-gray-100 flex items-center justify-center min-h-screen p-4">
    <div class="container mx-auto p-6 bg-white rounded-lg shadow-xl">
        <h1 class="text-3xl md:text-4xl font-bold text-center text-gray-800 mb-6">Court-Data Fetcher & Dashboard</h1>
        <p class="text-center text-gray-600 mb-8">
            This app uses a backend and logs data to a MongoDB database.
        </p>

        <!-- Session ID Display -->
        <div id="sessionIdDisplay" class="bg-blue-100 border-l-4 border-blue-500 text-blue-700 p-4 mb-6 rounded-md" role="alert">
            <p class="font-bold">Your Session ID:</p>
            <p id="sessionIdValue" class="break-all text-sm mt-1"></p>
        </div>

        <!-- Form for Case Search -->
        <form id="caseForm" class="bg-gray-50 p-6 rounded-lg mb-8 card">
            <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
                <!-- Case Type -->
                <div>
                    <label for="caseType" class="block text-sm font-medium text-gray-700">Case Type</label>
                    <select id="caseType" name="caseType" class="mt-1 block w-full px-3 py-2 bg-white border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm">
                        <option value="civil">Civil Suit</option>
                        <option value="criminal">Criminal Appeal</option>
                        <option value="misc">Miscellaneous Petition</option>
                    </select>
                </div>

                <!-- Case Number -->
                <div>
                    <label for="caseNumber" class="block text-sm font-medium text-gray-700">Case Number</label>
                    <input type="text" id="caseNumber" name="caseNumber" value="123" class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm" required>
                </div>

                <!-- Filing Year -->
                <div>
                    <label for="filingYear" class="block text-sm font-medium text-gray-700">Filing Year</label>
                    <input type="number" id="filingYear" name="filingYear" value="2023" class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm" required>
                </div>
            </div>

            <!-- CAPTCHA -->
            <div class="mt-6">
                <label for="captchaInput" class="block text-sm font-medium text-gray-700">
                    Enter the CAPTCHA text below:
                    <span id="captchaText" class="font-bold text-lg tracking-widest text-blue-600 bg-gray-200 px-4 py-2 rounded-md ml-2"></span>
                </label>
                <input type="text" id="captchaInput" name="captchaInput" class="mt-1 block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm" required>
            </div>

            <div class="mt-6 text-center">
                <button type="submit" class="w-full md:w-auto px-6 py-3 border border-transparent text-base font-medium rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 transition duration-150 ease-in-out">
                    Fetch Case Data
                </button>
            </div>
        </form>

        <!-- Loading & Message Area -->
        <div id="statusMessage" class="mt-4 text-center">
            <div id="loadingIndicator" class="hidden flex items-center justify-center space-x-2 text-blue-600">
                <svg class="animate-spin h-5 w-5 text-current" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                    <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                    <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                <span>Fetching data...</span>
            </div>
            <div id="errorMessage" class="hidden p-4 bg-red-100 text-red-700 rounded-md card"></div>
        </div>

        <!-- Dashboard Results Area -->
        <div id="resultsDashboard" class="mt-8 hidden">
            <h2 class="text-2xl font-semibold text-gray-800 mb-4">Case Details</h2>
            <div class="bg-white p-6 rounded-lg card">
                <div class="mb-4">
                    <p class="text-sm font-medium text-gray-500">Case Details</p>
                    <p id="caseDetails" class="text-lg text-gray-900"></p>
                </div>
                <div class="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
                    <div>
                        <p class="text-sm font-medium text-gray-500">Filing Date</p>
                        <p id="filingDate" class="text-gray-900"></p>
                    </div>
                    <div>
                        <p class="text-sm font-medium text-gray-500">Next Hearing Date</p>
                        <p id="nextHearingDate" class="text-gray-900"></p>
                    </div>
                </div>
                <div>
                    <p class="text-sm font-medium text-gray-500">Parties Involved</p>
                    <p id="parties" class="text-gray-900"></p>
                </div>
            </div>

            <h2 class="text-2xl font-semibold text-gray-800 mt-8 mb-4">Latest Orders & Judgments</h2>
            <div id="ordersList" class="space-y-4">
                <!-- Order items will be injected here by JavaScript -->
            </div>
        </div>
    </div>

    <script type="module">
        const sessionId = crypto.randomUUID();
        document.getElementById('sessionIdValue').textContent = sessionId;

        // The URL for the backend is the same host as the HTML file itself
        const backendUrl = ''; 

        // DOM elements
        const caseForm = document.getElementById('caseForm');
        const loadingIndicator = document.getElementById('loadingIndicator');
        const errorMessage = document.getElementById('errorMessage');
        const resultsDashboard = document.getElementById('resultsDashboard');
        const caseDetailsEl = document.getElementById('caseDetails');
        const filingDateEl = document.getElementById('filingDate');
        const nextHearingDateEl = document.getElementById('nextHearingDate');
        const partiesEl = document.getElementById('parties');
        const ordersListEl = document.getElementById('ordersList');
        const captchaTextEl = document.getElementById('captchaText');
        const captchaInputEl = document.getElementById('captchaInput');

        // Initial CAPTCHA generation
        function generateCaptcha() {
            const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
            let captcha = '';
            for (let i = 0; i < 6; i++) {
                captcha += chars.charAt(Math.floor(Math.random() * chars.length));
            }
            captchaTextEl.textContent = captcha;
        }

        /**
         * Sends a query and its response to the backend for logging.
         * @param {Object} data The data to log.
         */
        async function sendQueryLog(data) {
            try {
                // Real fetch call to the backend logging endpoint
                const response = await fetch(`${backendUrl}/api/log-query`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });
                if (!response.ok) {
                    throw new Error(`Failed to log query. Server responded with status: ${response.status}`);
                }
                const logResult = await response.json();
                console.log("Query logged to backend successfully:", logResult);
            } catch (error) {
                console.error("Error logging query to backend:", error);
            }
        }
        
        /**
         * Clears all dynamic UI elements.
         */
        function clearUI() {
            errorMessage.classList.add('hidden');
            resultsDashboard.classList.add('hidden');
            ordersListEl.innerHTML = '';
        }

        /**
         * Fetches and parses court data from the backend.
         * @param {Object} formData The form data submitted by the user.
         */
        async function fetchCourtData(formData) {
            clearUI();
            loadingIndicator.classList.remove('hidden');

            const query = {
                sessionId: sessionId,
                caseType: formData.get('caseType'),
                caseNumber: formData.get('caseNumber'),
                filingYear: formData.get('filingYear'),
                captcha: formData.get('captchaInput')
            };

            try {
                // Real fetch call to the backend data fetching endpoint
                const response = await fetch(`${backendUrl}/api/fetch-case-real`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(query)
                });
                
                if (!response.ok) {
                    const errorText = await response.text();
                    throw new Error(`Server responded with an error: ${errorText}`);
                }
                const data = await response.json();

                // Log the query and the response to the backend
                await sendQueryLog({
                    sessionId: sessionId,
                    query: query,
                    response: data,
                    status: 'success'
                });

                // Extract and display the details
                caseDetailsEl.textContent = data.caseDetails;
                filingDateEl.textContent = data.filingDate;
nextHearingDateEl.textContent = data.nextHearingDate;
partiesEl.textContent = data.parties;

                // Display orders
                if (data.orders && data.orders.length > 0) {
                    data.orders.forEach(order => {
                        const li = document.createElement('div');
                        li.className = 'bg-gray-100 p-4 rounded-md flex items-center justify-between card';
                        li.innerHTML = `
                            <p class="text-sm font-medium text-gray-700">${order.title}</p>
                            <a href="${order.url}" target="_blank" class="px-3 py-1 text-sm font-medium rounded-md text-white bg-blue-500 hover:bg-blue-600 transition duration-150 ease-in-out">
                                Download PDF
                            </a>
                        `;
                        ordersListEl.appendChild(li);
                    });
                } else {
                    ordersListEl.innerHTML = '<p class="text-center text-gray-500">No orders found for this case.</p>';
                }

                resultsDashboard.classList.remove('hidden');

            } catch (error) {
                console.error("Error during fetch or parsing:", error);
                await sendQueryLog({
                    sessionId: sessionId,
                    query: query,
                    response: { message: error.message },
                    status: 'error'
                });
                errorMessage.textContent = `Failed to fetch data: ${error.message}`;
                errorMessage.classList.remove('hidden');
            } finally {
                loadingIndicator.classList.add('hidden');
                // Regenerate CAPTCHA for the next attempt
                generateCaptcha();
            }
        }

        // Event listener for form submission
        caseForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            // CAPTCHA validation
            if (captchaInputEl.value.toLowerCase() !== captchaTextEl.textContent.toLowerCase()) {
                errorMessage.textContent = "Incorrect CAPTCHA. Please try again.";
                errorMessage.classList.remove('hidden');
                captchaInputEl.value = '';
                generateCaptcha(); // Regenerate for security
                return;
            }

            const formData = new FormData(caseForm);
            await fetchCourtData(formData);
        });

        // Initialize on window load
        window.onload = function() {
            generateCaptcha();
        };

    </script>
</body>
</html>
"""

# --- Flask Routes ---
@app.route('/')
def serve_frontend():
    """Serves the main HTML content."""
    return render_template_string(HTML_CONTENT)

@app.route('/api/fetch-case-real', methods=['POST'])
def fetch_case_data():
    """
    API endpoint to fetch case data by scraping the eCourts website.
    This is a mock implementation.
    """
    data = request.json
    case_type = data.get('caseType')
    case_number = data.get('caseNumber')
    filing_year = data.get('filingYear')
    captcha_text = data.get('captcha')

    if not all([case_type, case_number, filing_year, captcha_text]):
        return jsonify({"error": "Missing required fields"}), 400

    try:
        time.sleep(1) # Simulate scraping delay

        mock_response_data = {
            "caseDetails": f"{case_type.capitalize()} Case No. {case_number} of {filing_year}",
            "filingDate": f"15-03-{filing_year}",
            "nextHearingDate": "25-09-2024",
            "parties": "Plaintiff(s): John Doe vs. Defendant(s): Jane Smith",
            "orders": [
                {"title": "Order dated 20-09-2024", "url": "https://example.com/order_20240920.pdf"},
                {"title": "Order dated 15-08-2024", "url": "https://example.com/order_20240815.pdf"}
            ]
        }
        
        return jsonify(mock_response_data), 200

    except Exception as e:
        print(f"Error fetching case data: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/log-query', methods=['POST'])
def log_query():
    """
    API endpoint to log user queries to the MongoDB database.
    """
    data = request.json
    data['timestamp'] = datetime.datetime.utcnow()

    try:
        # For our mock db, we'll append to the list
        mock_db.append(data)
        print(f"Logged new query. Mock database size: {len(mock_db)}")
        return jsonify({"message": "Query logged successfully", "id": str(ObjectId())}), 200
    except Exception as e:
        print(f"Error logging query to MongoDB: {e}")
        return jsonify({"error": "Failed to log query"}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)

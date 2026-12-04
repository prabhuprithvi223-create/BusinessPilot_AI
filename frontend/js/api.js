// ======================================
// BUSINESSPILOT AI
// BACKEND API SERVICE
// ======================================

// ======================================
// BACKEND CONFIGURATION
// ======================================

// Same laptop:
// http://127.0.0.1:5000
//
// Different laptop on the same Wi-Fi:
// http://YOUR_LAPTOP_IPV4:5000

const API_BASE_URL = "http://127.0.0.1:5000";


// ======================================
// COMMON API REQUEST HANDLER
// ======================================

async function apiRequest(endpoint, options = {}) {

    try {

        const response = await fetch(
            `${API_BASE_URL}${endpoint}`,
            {
                ...options,

                headers: {
                    "Content-Type": "application/json",
                    ...options.headers
                }
            }
        );

        // Read server response
        const data = await response.json().catch(() => ({}));

        // Handle API errors
        if (!response.ok) {

            throw new Error(
                data.message ||
                data.error ||
                `Server error: ${response.status}`
            );

        }

        return data;

    } catch (error) {

        console.error("BusinessPilot API Error:", error);

        if (error instanceof TypeError) {

            throw new Error(
                "Cannot connect to backend. Please check whether Flask is running."
            );

        }

        throw error;

    }

}


// ======================================
// GET REQUEST
// ======================================

async function apiGet(endpoint) {

    return apiRequest(endpoint, {
        method: "GET"
    });

}


// ======================================
// POST REQUEST
// ======================================

async function apiPost(endpoint, body) {

    return apiRequest(endpoint, {
        method: "POST",
        body: JSON.stringify(body)
    });

}


// ======================================
// PUT REQUEST
// ======================================

async function apiPut(endpoint, body) {

    return apiRequest(endpoint, {
        method: "PUT",
        body: JSON.stringify(body)
    });

}


// ======================================
// DELETE REQUEST
// ======================================

async function apiDelete(endpoint) {

    return apiRequest(endpoint, {
        method: "DELETE"
    });

}


// ======================================
// CONNECTION TEST
// ======================================

async function testBackendConnection() {

    try {

        const result = await apiGet("/");

        console.log("Backend Connected Successfully!");
        console.log("Backend Response:", result);

        return true;

    } catch (error) {

        console.error("Backend Connection Failed:", error.message);

        return false;

    }

}


// ======================================
// API SERVICE INITIALIZED
// ======================================

console.log("BusinessPilot AI API service loaded.");
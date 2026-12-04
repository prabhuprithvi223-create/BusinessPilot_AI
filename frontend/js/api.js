
// ======================================
// BUSINESSPILOT AI - BACKEND API SERVICE
// ======================================

// Replace this with Prithvi's laptop IPv4 address.
// Example: http://192.168.1.105:5000
const API_BASE_URL = "http://PRITHVI_LAPTOP_IP:5000";

// Common API request handler
async function apiRequest(endpoint, options = {}) {

    if (API_BASE_URL.includes("PRITHVI_LAPTOP_IP")) {
        throw new Error("Please configure the backend laptop IP address in api.js.");
    }

    try {
        const response = await fetch(`${API_BASE_URL}${endpoint}`, {
            ...options,
            headers: {
                "Content-Type": "application/json",
                ...options.headers
            }
        });

        const data = await response.json().catch(() => ({}));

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
                "Cannot connect to backend. Check the server and laptop network connection."
            );
        }

        throw error;
    }
}

// GET
async function apiGet(endpoint) {
    return apiRequest(endpoint, {
        method: "GET"
    });
}

// POST
async function apiPost(endpoint, body) {
    return apiRequest(endpoint, {
        method: "POST",
        body: JSON.stringify(body)
    });
}

// PUT
async function apiPut(endpoint, body) {
    return apiRequest(endpoint, {
        method: "PUT",
        body: JSON.stringify(body)
    });
}

// DELETE
async function apiDelete(endpoint) {
    return apiRequest(endpoint, {
        method: "DELETE"
    });
}

console.log("BusinessPilot AI API service loaded.");

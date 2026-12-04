
// ======================================
// BUSINESSPILOT AI - BACKEND API SERVICE
// ======================================

// Backend runs on another laptop.
// We will configure its IP address when the Flask backend is ready.
const API_BASE_URL = "";

async function apiRequest(endpoint, options = {}) {

    if (!API_BASE_URL) {
        throw new Error("Backend URL has not been configured yet.");
    }

    const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...options.headers
        }
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(data.message || data.error || `API Error: ${response.status}`);
    }

    return data;
}

// GET request
async function apiGet(endpoint) {
    return apiRequest(endpoint, {
        method: "GET"
    });
}

// POST request
async function apiPost(endpoint, body) {
    return apiRequest(endpoint, {
        method: "POST",
        body: JSON.stringify(body)
    });
}

// PUT request
async function apiPut(endpoint, body) {
    return apiRequest(endpoint, {
        method: "PUT",
        body: JSON.stringify(body)
    });
}

// DELETE request
async function apiDelete(endpoint) {
    return apiRequest(endpoint, {
        method: "DELETE"
    });
}

console.log("BusinessPilot AI API service loaded.");

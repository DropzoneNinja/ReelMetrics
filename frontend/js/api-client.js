/**
 * API Client for Media Stats Monitor
 *
 * Handles all HTTP communication with the backend API including:
 * - HTTP Basic Authentication
 * - Request/response formatting
 * - Error handling and retry logic
 * - Credential management
 */

/**
 * API Client Error Classes
 */
class APIError extends Error {
    constructor(message, status, response) {
        super(message);
        this.name = 'APIError';
        this.status = status;
        this.response = response;
    }
}

class AuthenticationError extends APIError {
    constructor(message = 'Authentication failed') {
        super(message, 401, null);
        this.name = 'AuthenticationError';
    }
}

class NetworkError extends APIError {
    constructor(message = 'Network request failed') {
        super(message, 0, null);
        this.name = 'NetworkError';
    }
}

/**
 * Main API Client Class
 */
class APIClient {
    /**
     * Initialize API client
     * @param {string} baseURL - Base URL for API (default: /api/v1)
     */
    constructor(baseURL = '/api/v1') {
        this.baseURL = baseURL;
        this.credentials = this._loadCredentials();
    }

    /**
     * Load credentials from localStorage
     * @private
     * @returns {Object|null} Credentials object or null
     */
    _loadCredentials() {
        try {
            const stored = localStorage.getItem('msm_credentials');
            if (stored) {
                return JSON.parse(stored);
            }
        } catch (error) {
            console.error('Failed to load credentials from localStorage:', error);
        }
        return null;
    }

    /**
     * Save credentials to localStorage
     * @param {string} username - Username
     * @param {string} password - Password
     */
    saveCredentials(username, password) {
        this.credentials = { username, password };
        try {
            localStorage.setItem('msm_credentials', JSON.stringify(this.credentials));
        } catch (error) {
            console.error('Failed to save credentials to localStorage:', error);
        }
    }

    /**
     * Clear stored credentials
     */
    clearCredentials() {
        this.credentials = null;
        try {
            localStorage.removeItem('msm_credentials');
        } catch (error) {
            console.error('Failed to clear credentials from localStorage:', error);
        }
    }

    /**
     * Check if credentials are configured
     * @returns {boolean}
     */
    hasCredentials() {
        return this.credentials !== null &&
               this.credentials.username &&
               this.credentials.password;
    }

    /**
     * Generate Basic Auth header value
     * @private
     * @returns {string} Base64 encoded credentials
     */
    _getAuthHeader() {
        if (!this.hasCredentials()) {
            throw new AuthenticationError('No credentials configured');
        }

        const { username, password } = this.credentials;
        const credentials = btoa(`${username}:${password}`);
        return `Basic ${credentials}`;
    }

    /**
     * Make HTTP request with authentication
     * @private
     * @param {string} endpoint - API endpoint (relative to baseURL)
     * @param {Object} options - Fetch options
     * @returns {Promise<Object>} Response data
     * @throws {APIError} On request failure
     */
    async _request(endpoint, options = {}) {
        const url = `${this.baseURL}${endpoint}`;

        // Build headers
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers
        };

        // Add authentication if endpoint requires it (not /health)
        if (endpoint !== '/health' && this.hasCredentials()) {
            headers['Authorization'] = this._getAuthHeader();
        }

        const requestOptions = {
            ...options,
            headers
        };

        try {
            const response = await fetch(url, requestOptions);

            // Handle authentication errors
            if (response.status === 401) {
                throw new AuthenticationError('Invalid credentials');
            }

            // Handle other HTTP errors
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new APIError(
                    errorData.message || `HTTP ${response.status}: ${response.statusText}`,
                    response.status,
                    errorData
                );
            }

            // Parse JSON response
            const data = await response.json();
            return data;

        } catch (error) {
            // Re-throw API errors
            if (error instanceof APIError) {
                throw error;
            }

            // Network errors (no internet, CORS, timeout, etc.)
            if (error instanceof TypeError || error.name === 'NetworkError') {
                throw new NetworkError('Failed to connect to server');
            }

            // Unknown errors
            throw new APIError(
                error.message || 'Unknown error occurred',
                0,
                null
            );
        }
    }

    /**
     * Health check endpoint (no authentication required)
     * @returns {Promise<Object>} Health status
     */
    async getHealth() {
        return this._request('/health', { method: 'GET' });
    }

    /**
     * Get current metrics from all collectors
     * @returns {Promise<Object>} Current metrics
     * @throws {AuthenticationError} If credentials are not configured or invalid
     */
    async getCurrentMetrics() {
        return this._request('/metrics/current', { method: 'GET' });
    }

    /**
     * Get historical download metrics
     * @param {number} hours - Number of hours of history to fetch (default: 24)
     * @returns {Promise<Object>} Historical download metrics
     */
    async getDownloadHistory(hours = 24) {
        return this._request(`/metrics/history/download?hours=${hours}`, { method: 'GET' });
    }

    /**
     * Get historical disk metrics
     * @param {number} hours - Number of hours of history to fetch (default: 24)
     * @param {string} volume - Optional volume path filter
     * @returns {Promise<Object>} Historical disk metrics
     */
    async getDiskHistory(hours = 24, volume = null) {
        const volumeParam = volume ? `&volume=${encodeURIComponent(volume)}` : '';
        return this._request(`/metrics/history/disk?hours=${hours}${volumeParam}`, { method: 'GET' });
    }

    /**
     * Get historical library metrics
     * @param {number} hours - Number of hours of history to fetch (default: 24)
     * @returns {Promise<Object>} Historical library metrics
     */
    async getLibraryHistory(hours = 24) {
        return this._request(`/metrics/history/library?hours=${hours}`, { method: 'GET' });
    }

    /**
     * Test credentials by making an authenticated request
     * @returns {Promise<boolean>} True if credentials are valid
     */
    async testCredentials() {
        try {
            await this.getCurrentMetrics();
            return true;
        } catch (error) {
            if (error instanceof AuthenticationError) {
                return false;
            }
            // Other errors don't necessarily mean invalid credentials
            throw error;
        }
    }
}

/**
 * Credential Manager UI Helper
 *
 * Provides methods to prompt user for credentials and manage authentication state
 */
class CredentialManager {
    /**
     * Initialize credential manager
     * @param {APIClient} apiClient - API client instance
     */
    constructor(apiClient) {
        this.apiClient = apiClient;
    }

    /**
     * Check if credentials are required and prompt if needed
     * @returns {Promise<boolean>} True if credentials are available
     */
    async ensureCredentials() {
        // Check if credentials exist
        if (this.apiClient.hasCredentials()) {
            // Test if they're valid
            try {
                const isValid = await this.apiClient.testCredentials();
                if (isValid) {
                    return true;
                }
                // Invalid credentials - clear and re-prompt
                this.apiClient.clearCredentials();
            } catch (error) {
                // Network error or other issue - don't clear credentials yet
                if (error instanceof NetworkError) {
                    // Can't test credentials due to network, assume they're ok
                    return true;
                }
                // Other error - re-prompt
                this.apiClient.clearCredentials();
            }
        }

        // Prompt for credentials
        return this.promptForCredentials();
    }

    /**
     * Prompt user for credentials using browser prompt
     * @returns {Promise<boolean>} True if credentials were provided
     */
    async promptForCredentials() {
        const username = prompt('Please enter your username:');
        if (!username) {
            return false;
        }

        const password = prompt('Please enter your password:');
        if (!password) {
            return false;
        }

        // Save and test credentials
        this.apiClient.saveCredentials(username, password);

        try {
            const isValid = await this.apiClient.testCredentials();
            if (isValid) {
                return true;
            } else {
                alert('Invalid credentials. Please try again.');
                this.apiClient.clearCredentials();
                return false;
            }
        } catch (error) {
            if (error instanceof NetworkError) {
                // Can't test due to network - save credentials anyway
                alert('Cannot verify credentials (network error). Credentials saved.');
                return true;
            }
            alert(`Error testing credentials: ${error.message}`);
            this.apiClient.clearCredentials();
            return false;
        }
    }

    /**
     * Clear credentials and reload page
     */
    logout() {
        if (confirm('Are you sure you want to log out?')) {
            this.apiClient.clearCredentials();
            window.location.reload();
        }
    }
}

/**
 * Export singleton instances
 */
// Create global API client instance
const apiClient = new APIClient('/api/v1');

// Create global credential manager
const credentialManager = new CredentialManager(apiClient);

// Export for use in other modules
window.apiClient = apiClient;
window.credentialManager = credentialManager;

// Also export classes for testing/extension
window.APIClient = APIClient;
window.APIError = APIError;
window.AuthenticationError = AuthenticationError;
window.NetworkError = NetworkError;

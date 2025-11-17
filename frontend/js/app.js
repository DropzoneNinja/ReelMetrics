/**
 * Application Entry Point for Media Stats Monitor
 *
 * Handles:
 * - Application initialization
 * - Credential management
 * - Dashboard lifecycle
 * - Page visibility handling
 * - Global error handling
 */

/**
 * Application Controller
 */
class Application {
    constructor() {
        this.dashboard = null;
        this.chartManager = null;
        this.isInitialized = false;
    }

    /**
     * Initialize the application
     */
    async init() {
        console.log('Media Stats Monitor - Starting...');

        try {
            // Setup global error handlers
            this.setupErrorHandlers();

            // Setup page visibility handler
            this.setupVisibilityHandler();

            // Ensure credentials are available
            const hasCredentials = await window.credentialManager.ensureCredentials();

            if (!hasCredentials) {
                this.showError(
                    'Authentication Required',
                    'You must provide valid credentials to access the dashboard.'
                );
                return;
            }

            // Initialize dashboard
            this.dashboard = new window.Dashboard(window.apiClient, 10000);
            await this.dashboard.init();

            // Initialize chart manager for historical data (US4)
            this.chartManager = new window.ChartManager(window.apiClient);
            await this.chartManager.init();

            this.isInitialized = true;
            console.log(' Application initialized successfully');

        } catch (error) {
            console.error('Application initialization failed:', error);
            this.showError(
                'Initialization Failed',
                `Failed to start application: ${error.message}`
            );
        }
    }

    /**
     * Setup global error handlers
     */
    setupErrorHandlers() {
        // Catch unhandled promise rejections
        window.addEventListener('unhandledrejection', (event) => {
            console.error('Unhandled promise rejection:', event.reason);

            // Don't show error UI for every promise rejection
            // (Dashboard will handle API errors)
            event.preventDefault();
        });

        // Catch global JavaScript errors
        window.addEventListener('error', (event) => {
            console.error('Global error:', event.error);

            // Show error UI for critical errors
            if (event.error && event.error.message) {
                this.showError('Application Error', event.error.message);
            }
        });

        console.log('Global error handlers registered');
    }

    /**
     * Setup page visibility change handler
     *
     * Pauses auto-refresh when page is hidden, resumes when visible
     */
    setupVisibilityHandler() {
        document.addEventListener('visibilitychange', () => {
            if (!this.dashboard) return;

            if (document.hidden) {
                console.log('Page hidden - pausing auto-refresh');
                this.dashboard.stopAutoRefresh();
            } else {
                console.log('Page visible - resuming auto-refresh');
                this.dashboard.startAutoRefresh();
                // Immediate refresh when returning to page
                this.dashboard.refresh();
            }
        });

        console.log('Page visibility handler registered');
    }

    /**
     * Display error message to user
     * @param {string} title - Error title
     * @param {string} message - Error message
     */
    showError(title, message) {
        const errorContainer = document.getElementById('error-container');
        if (!errorContainer) {
            // Fallback to alert if container doesn't exist
            alert(`${title}\n\n${message}`);
            return;
        }

        errorContainer.innerHTML = `
            <div class="error-message">
                <div class="error-message__title">${this._escapeHtml(title)}</div>
                <div class="error-message__text">${this._escapeHtml(message)}</div>
            </div>
        `;
    }

    /**
     * Escape HTML to prevent XSS
     * @private
     * @param {string} text - Text to escape
     * @returns {string} Escaped text
     */
    _escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    /**
     * Cleanup and destroy application
     */
    destroy() {
        if (this.dashboard) {
            this.dashboard.destroy();
            this.dashboard = null;
        }
        if (this.chartManager) {
            this.chartManager.destroy();
            this.chartManager = null;
        }
        this.isInitialized = false;
        console.log('Application destroyed');
    }
}

/**
 * Initialize application when DOM is ready
 */
document.addEventListener('DOMContentLoaded', async () => {
    console.log('DOM Content Loaded');

    // Create and initialize application
    const app = new Application();
    await app.init();

    // Expose app instance for debugging
    window.app = app;
});

/**
 * Cleanup before page unload
 */
window.addEventListener('beforeunload', () => {
    if (window.app) {
        window.app.destroy();
    }
});

/**
 * Development helpers (only in development)
 */
if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
    console.log('Development mode detected');

    // Expose utility functions for debugging
    window.devTools = {
        /**
         * Clear stored credentials
         */
        clearCredentials: () => {
            window.credentialManager.logout();
        },

        /**
         * Force refresh dashboard
         */
        refresh: () => {
            if (window.app && window.app.dashboard) {
                window.app.dashboard.refresh();
            } else {
                console.error('Dashboard not initialized');
            }
        },

        /**
         * Test API connection
         */
        testConnection: async () => {
            try {
                const health = await window.apiClient.getHealth();
                console.log('Health check:', health);
                return health;
            } catch (error) {
                console.error('Health check failed:', error);
                throw error;
            }
        },

        /**
         * Get current metrics
         */
        getMetrics: async () => {
            try {
                const metrics = await window.apiClient.getCurrentMetrics();
                console.log('Current metrics:', metrics);
                return metrics;
            } catch (error) {
                console.error('Failed to get metrics:', error);
                throw error;
            }
        },

        /**
         * Set refresh interval
         * @param {number} intervalMs - Interval in milliseconds
         */
        setRefreshInterval: (intervalMs) => {
            if (window.app && window.app.dashboard) {
                window.app.dashboard.refreshInterval = intervalMs;
                window.app.dashboard.startAutoRefresh();
                console.log(`Refresh interval set to ${intervalMs}ms`);
            } else {
                console.error('Dashboard not initialized');
            }
        }
    };

    console.log('Development tools available via window.devTools');
    console.log('Available commands:');
    console.log('  - devTools.clearCredentials()');
    console.log('  - devTools.refresh()');
    console.log('  - devTools.testConnection()');
    console.log('  - devTools.getMetrics()');
    console.log('  - devTools.setRefreshInterval(ms)');
}

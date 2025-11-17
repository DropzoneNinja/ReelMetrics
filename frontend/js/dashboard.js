/**
 * Dashboard Controller for Media Stats Monitor
 *
 * Handles:
 * - Metric data fetching and rendering
 * - Auto-refresh functionality
 * - UI state management
 * - Error handling and display
 */

/**
 * Dashboard Controller Class
 */
class Dashboard {
    /**
     * Initialize dashboard
     * @param {APIClient} apiClient - API client instance
     * @param {number} refreshInterval - Auto-refresh interval in milliseconds (default: 10000)
     */
    constructor(apiClient, refreshInterval = 10000) {
        this.apiClient = apiClient;
        this.refreshInterval = refreshInterval;
        this.refreshTimer = null;
        this.isRefreshing = false;
        this.lastUpdateTime = null;

        // DOM element references
        this.elements = {
            dashboard: document.getElementById('dashboard'),
            statusIndicator: document.getElementById('status-indicator'),
            lastUpdated: document.getElementById('last-updated'),
            errorContainer: document.getElementById('error-container')
        };
    }

    /**
     * Initialize dashboard and start auto-refresh
     */
    async init() {
        console.log('Initializing dashboard...');

        // Initial data fetch
        await this.refresh();

        // Start auto-refresh
        this.startAutoRefresh();

        console.log('Dashboard initialized');
    }

    /**
     * Start auto-refresh timer
     */
    startAutoRefresh() {
        if (this.refreshTimer) {
            clearInterval(this.refreshTimer);
        }

        this.refreshTimer = setInterval(() => {
            this.refresh();
        }, this.refreshInterval);

        console.log(`Auto-refresh started (interval: ${this.refreshInterval}ms)`);
    }

    /**
     * Stop auto-refresh timer
     */
    stopAutoRefresh() {
        if (this.refreshTimer) {
            clearInterval(this.refreshTimer);
            this.refreshTimer = null;
            console.log('Auto-refresh stopped');
        }
    }

    /**
     * Fetch and render latest metrics
     * @returns {Promise<void>}
     */
    async refresh() {
        // Prevent concurrent refreshes
        if (this.isRefreshing) {
            console.log('Refresh already in progress, skipping...');
            return;
        }

        this.isRefreshing = true;

        try {
            // Fetch current metrics
            const data = await this.apiClient.getCurrentMetrics();

            // Clear any previous errors
            this.clearError();

            // Render metrics
            this.renderDownloadMetric(data.download);
            this.renderDiskMetrics(data.disk);
            this.renderLibraryStats(data.library);

            // Update status indicator
            this.updateStatusIndicator('connected');

            // Update last updated timestamp
            this.lastUpdateTime = new Date();
            this.updateLastUpdatedDisplay();

        } catch (error) {
            console.error('Failed to refresh metrics:', error);
            this.handleError(error);
        } finally {
            this.isRefreshing = false;
        }
    }

    /**
     * Render download metrics (SABNZBD)
     * @param {Object} metric - Download metric data
     */
    renderDownloadMetric(metric) {
        const container = document.getElementById('download-metrics');
        if (!container) {
            console.warn('Download metrics container not found');
            return;
        }

        // Determine status badge class
        const statusClass = this._getStatusBadgeClass(metric.status, metric.connection_status);

        // Format speed
        const speedDisplay = metric.speed_mbps !== undefined
            ? `${metric.speed_mbps} Mbps`
            : 'N/A';

        // Format queue size
        const queueSizeDisplay = metric.queue_size_gb !== undefined
            ? `${metric.queue_size_gb} GB`
            : 'N/A';

        // Format time left
        const timeLeftDisplay = metric.time_left || 'N/A';

        // Build HTML
        container.innerHTML = `
            <div class="metric-card">
                <div class="metric-card__header">
                    <h2 class="metric-card__title">Download Monitor</h2>
                    <span class="metric-card__badge ${statusClass}">
                        ${metric.connection_status}
                    </span>
                </div>
                <div class="metric-card__body">
                    ${metric.message ? `
                        <div class="metric-row">
                            <span class="metric-row__label">${metric.message}</span>
                        </div>
                    ` : ''}
                    <div class="metric-row">
                        <span class="metric-row__label">Status</span>
                        <span class="metric-row__value">${this._escapeHtml(metric.status)}</span>
                    </div>
                    <div class="metric-row">
                        <span class="metric-row__label">Download Speed</span>
                        <span class="metric-row__value metric-row__value--large ${metric.speed_bytes_per_sec > 0 ? 'metric-row__value--success' : ''}">
                            ${speedDisplay}
                        </span>
                    </div>
                    <div class="metric-row">
                        <span class="metric-row__label">Queue Size</span>
                        <span class="metric-row__value">${metric.queue_size || 0} items (${queueSizeDisplay})</span>
                    </div>
                    <div class="metric-row">
                        <span class="metric-row__label">Time Remaining</span>
                        <span class="metric-row__value">${timeLeftDisplay}</span>
                    </div>
                </div>
            </div>
        `;
    }

    /**
     * Render disk metrics
     * @param {Array} metrics - Array of disk metric objects
     */
    renderDiskMetrics(metrics) {
        const container = document.getElementById('disk-metrics');
        if (!container) {
            console.warn('Disk metrics container not found');
            return;
        }

        // No disk metrics yet
        if (!metrics || metrics.length === 0) {
            container.innerHTML = `
                <div class="metric-card">
                    <div class="metric-card__header">
                        <h2 class="metric-card__title">Disk Usage</h2>
                        <span class="metric-card__badge metric-card__badge--idle">No Data</span>
                    </div>
                    <div class="metric-card__body">
                        <div class="metric-row">
                            <span class="metric-row__label">Waiting for disk metrics collection...</span>
                        </div>
                    </div>
                </div>
            `;
            return;
        }

        // Render each volume as a separate card
        const cards = metrics.map(metric => {
            // Determine badge and color classes based on warning level
            let badgeClass = 'metric-card__badge--idle';
            let percentClass = '';

            if (metric.warning_level === 'critical') {
                badgeClass = 'metric-card__badge--error';
                percentClass = 'metric-row__value--error';
            } else if (metric.warning_level === 'warning') {
                badgeClass = 'metric-card__badge--unreachable';
                percentClass = 'metric-row__value--warning';
            }

            return `
                <div class="metric-card">
                    <div class="metric-card__header">
                        <h2 class="metric-card__title">Disk: ${this._escapeHtml(metric.volume_path)}</h2>
                        <span class="metric-card__badge ${badgeClass}">
                            ${metric.percent_used.toFixed(1)}% Used
                        </span>
                    </div>
                    <div class="metric-card__body">
                        <div class="metric-row">
                            <span class="metric-row__label">Usage</span>
                            <span class="metric-row__value ${percentClass}">
                                ${metric.used_gb} GB / ${metric.total_gb} GB
                            </span>
                        </div>
                        <div class="metric-row">
                            <span class="metric-row__label">Available</span>
                            <span class="metric-row__value">
                                ${metric.available_gb} GB
                            </span>
                        </div>
                        <div class="metric-row">
                            <span class="metric-row__label">Status</span>
                            <span class="metric-row__value ${percentClass}">
                                ${metric.warning_level === 'critical' ? 'Critical' :
                                  metric.warning_level === 'warning' ? 'Warning' : 'Normal'}
                            </span>
                        </div>
                    </div>
                </div>
            `;
        }).join('');

        container.innerHTML = cards;
    }

    /**
     * Render library statistics
     * @param {Object} stats - Library statistics data
     */
    renderLibraryStats(stats) {
        const container = document.getElementById('library-stats');
        if (!container) {
            console.warn('Library stats container not found');
            return;
        }

        // No data collected yet
        if (stats.message) {
            container.innerHTML = `
                <div class="metric-card">
                    <div class="metric-card__header">
                        <h2 class="metric-card__title">Media Library</h2>
                        <span class="metric-card__badge metric-card__badge--idle">No Data</span>
                    </div>
                    <div class="metric-card__body">
                        <div class="metric-row">
                            <span class="metric-row__label">${this._escapeHtml(stats.message)}</span>
                        </div>
                    </div>
                </div>
            `;
            return;
        }

        // Determine badge class based on connection status
        let badgeClass = 'metric-card__badge--idle';
        let badgeText = stats.connection_status;

        if (stats.connection_status === 'Connected') {
            badgeClass = 'metric-card__badge--downloading';
            badgeText = 'Connected';
        } else if (stats.connection_status === 'Unreachable') {
            badgeClass = 'metric-card__badge--unreachable';
            badgeText = 'Unreachable';
        } else if (stats.connection_status === 'AuthError') {
            badgeClass = 'metric-card__badge--error';
            badgeText = 'Auth Error';
        }

        // Calculate total items
        const totalItems = stats.movie_count + stats.series_count + stats.episode_count;

        // Render library statistics
        container.innerHTML = `
            <div class="metric-card">
                <div class="metric-card__header">
                    <h2 class="metric-card__title">Media Library</h2>
                    <span class="metric-card__badge ${badgeClass}">
                        ${badgeText}
                    </span>
                </div>
                <div class="metric-card__body">
                    <div class="metric-row">
                        <span class="metric-row__label">Total Items</span>
                        <span class="metric-row__value metric-row__value--large">
                            ${totalItems.toLocaleString()}
                        </span>
                    </div>
                    <div class="metric-row">
                        <span class="metric-row__label">Movies</span>
                        <span class="metric-row__value">${stats.movie_count.toLocaleString()}</span>
                    </div>
                    <div class="metric-row">
                        <span class="metric-row__label">TV Series</span>
                        <span class="metric-row__value">${stats.series_count.toLocaleString()}</span>
                    </div>
                    <div class="metric-row">
                        <span class="metric-row__label">Episodes</span>
                        <span class="metric-row__value">${stats.episode_count.toLocaleString()}</span>
                    </div>
                    ${stats.last_scan_time ? `
                        <div class="metric-row">
                            <span class="metric-row__label">Last Scan</span>
                            <span class="metric-row__value">${new Date(stats.last_scan_time).toLocaleString()}</span>
                        </div>
                    ` : ''}
                </div>
            </div>
        `;
    }

    /**
     * Update status indicator in header
     * @param {string} status - Status ('connected', 'error', 'loading')
     */
    updateStatusIndicator(status) {
        if (!this.elements.statusIndicator) return;

        // Remove existing status classes
        this.elements.statusIndicator.classList.remove(
            'status-indicator--connected',
            'status-indicator--error'
        );

        // Add appropriate class
        if (status === 'connected') {
            this.elements.statusIndicator.classList.add('status-indicator--connected');
        } else if (status === 'error') {
            this.elements.statusIndicator.classList.add('status-indicator--error');
        }

        // Update text
        const statusText = this.elements.statusIndicator.querySelector('.status-indicator__text');
        if (statusText) {
            statusText.textContent = status === 'connected' ? 'Connected' : 'Disconnected';
        }
    }

    /**
     * Update last updated timestamp display
     */
    updateLastUpdatedDisplay() {
        if (!this.elements.lastUpdated || !this.lastUpdateTime) return;

        const timeString = this.lastUpdateTime.toLocaleTimeString('en-US', {
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit',
            hour12: false
        });

        this.elements.lastUpdated.textContent = `Last updated: ${timeString}`;
    }

    /**
     * Display error message
     * @param {Error} error - Error object
     */
    handleError(error) {
        console.error('Dashboard error:', error);

        // Update status indicator
        this.updateStatusIndicator('error');

        // Display error message
        if (this.elements.errorContainer) {
            let errorTitle = 'Connection Error';
            let errorMessage = 'Failed to fetch metrics. Please check your connection.';

            if (error instanceof window.AuthenticationError) {
                errorTitle = 'Authentication Failed';
                errorMessage = 'Invalid credentials. Please refresh the page to re-enter credentials.';
            } else if (error instanceof window.NetworkError) {
                errorTitle = 'Network Error';
                errorMessage = 'Cannot connect to the server. Please check if the service is running.';
            } else if (error instanceof window.APIError) {
                errorTitle = 'API Error';
                errorMessage = error.message || 'An error occurred while fetching data.';
            }

            this.elements.errorContainer.innerHTML = `
                <div class="error-message">
                    <div class="error-message__title">${this._escapeHtml(errorTitle)}</div>
                    <div class="error-message__text">${this._escapeHtml(errorMessage)}</div>
                </div>
            `;
        }
    }

    /**
     * Clear error display
     */
    clearError() {
        if (this.elements.errorContainer) {
            this.elements.errorContainer.innerHTML = '';
        }
    }

    /**
     * Get badge CSS class based on status
     * @private
     * @param {string} status - Download status
     * @param {string} connectionStatus - Connection status
     * @returns {string} CSS class name
     */
    _getStatusBadgeClass(status, connectionStatus) {
        if (connectionStatus === 'Connected') {
            if (status === 'Downloading') {
                return 'metric-card__badge--downloading';
            } else if (status === 'Idle') {
                return 'metric-card__badge--idle';
            } else if (status === 'Error') {
                return 'metric-card__badge--error';
            }
        } else if (connectionStatus === 'Unreachable') {
            return 'metric-card__badge--unreachable';
        } else if (connectionStatus === 'AuthError') {
            return 'metric-card__badge--error';
        }

        return 'metric-card__badge--idle';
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
     * Destroy dashboard and clean up
     */
    destroy() {
        this.stopAutoRefresh();
        console.log('Dashboard destroyed');
    }
}

// Export Dashboard class
window.Dashboard = Dashboard;

/**
 * Charts Module for Media Stats Monitor
 *
 * Handles historical data visualization using Chart.js
 */

class ChartManager {
    /**
     * Initialize Chart Manager
     * @param {APIClient} apiClient - API client instance
     */
    constructor(apiClient) {
        this.apiClient = apiClient;
        this.charts = {};
        this.currentTimeRange = 24; // hours
        this.refreshInterval = null;
    }

    /**
     * Initialize all charts
     */
    async init() {
        console.log('Initializing ChartManager...');

        // Add charts section to dashboard
        this.injectChartsSection();

        // Setup time range selectors
        this.setupTimeRangeSelectors();

        // Create charts
        await this.createDownloadChart();
        await this.createDiskChart();
        await this.createLibraryChart();

        // Start auto-refresh (every 2 minutes)
        this.startAutoRefresh();

        console.log('ChartManager initialized');
    }

    /**
     * Inject charts section into DOM
     */
    injectChartsSection() {
        const dashboard = document.getElementById('dashboard');
        if (!dashboard) return;

        const chartsHTML = `
            <div class="charts-section">
                <div class="charts-header">
                    <h2>Historical Trends</h2>
                    <div class="time-range-selector">
                        <button class="time-range-btn active" data-hours="24">24 Hours</button>
                        <button class="time-range-btn" data-hours="168">7 Days</button>
                        <button class="time-range-btn" data-hours="720">30 Days</button>
                    </div>
                </div>

                <div class="chart-container">
                    <h3>Download Speed</h3>
                    <div class="chart-wrapper">
                        <canvas id="download-chart"></canvas>
                    </div>
                </div>

                <div class="chart-container">
                    <h3>Disk Usage</h3>
                    <div class="chart-wrapper">
                        <canvas id="disk-chart"></canvas>
                    </div>
                </div>

                <div class="chart-container">
                    <h3>Library Growth</h3>
                    <div class="chart-wrapper">
                        <canvas id="library-chart"></canvas>
                    </div>
                </div>
            </div>
        `;

        dashboard.insertAdjacentHTML('beforeend', chartsHTML);
    }

    /**
     * Setup time range selector buttons
     */
    setupTimeRangeSelectors() {
        const buttons = document.querySelectorAll('.time-range-btn');
        buttons.forEach(btn => {
            btn.addEventListener('click', async () => {
                // Update active state
                buttons.forEach(b => b.classList.remove('active'));
                btn.classList.add('active');

                // Update time range and refresh charts
                this.currentTimeRange = parseInt(btn.dataset.hours);
                await this.refreshAllCharts();
            });
        });
    }

    /**
     * Create download speed chart
     */
    async createDownloadChart() {
        try {
            const data = await this.apiClient.getDownloadHistory(this.currentTimeRange);

            const ctx = document.getElementById('download-chart');
            if (!ctx) return;

            // Prepare data
            const labels = data.metrics.map(m => this.formatTimestamp(m.timestamp));
            const speedData = data.metrics.map(m => m.speed_mbps);

            // Destroy existing chart
            if (this.charts.download) {
                this.charts.download.destroy();
            }

            // Create chart
            this.charts.download = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: labels,
                    datasets: [{
                        label: 'Download Speed (Mbps)',
                        data: speedData,
                        borderColor: '#3b82f6',
                        backgroundColor: 'rgba(59, 130, 246, 0.1)',
                        borderWidth: 2,
                        tension: 0.4,
                        fill: true
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    interaction: {
                        mode: 'index',
                        intersect: false
                    },
                    plugins: {
                        legend: {
                            display: true,
                            position: 'top'
                        },
                        tooltip: {
                            enabled: true,
                            mode: 'index',
                            callbacks: {
                                label: function(context) {
                                    return `${context.dataset.label}: ${context.parsed.y.toFixed(2)} Mbps`;
                                }
                            }
                        }
                    },
                    scales: {
                        x: {
                            display: true,
                            title: {
                                display: true,
                                text: 'Time'
                            },
                            ticks: {
                                maxTicksLimit: 12
                            }
                        },
                        y: {
                            display: true,
                            title: {
                                display: true,
                                text: 'Speed (Mbps)'
                            },
                            beginAtZero: true
                        }
                    }
                }
            });

            console.log(`Download chart created with ${data.metrics.length} data points`);
        } catch (error) {
            console.error('Failed to create download chart:', error);
        }
    }

    /**
     * Create disk usage chart
     */
    async createDiskChart() {
        try {
            const data = await this.apiClient.getDiskHistory(this.currentTimeRange);

            const ctx = document.getElementById('disk-chart');
            if (!ctx) return;

            // Group data by volume
            const volumes = {};
            data.metrics.forEach(m => {
                if (!volumes[m.volume_path]) {
                    volumes[m.volume_path] = {
                        labels: [],
                        data: []
                    };
                }
                volumes[m.volume_path].labels.push(this.formatTimestamp(m.timestamp));
                volumes[m.volume_path].data.push(m.percent_used);
            });

            // Create datasets for each volume
            const colors = ['#ef4444', '#f59e0b', '#10b981', '#6366f1', '#ec4899'];
            const datasets = Object.keys(volumes).map((volume, index) => ({
                label: `${volume} (%)`,
                data: volumes[volume].data,
                borderColor: colors[index % colors.length],
                backgroundColor: `${colors[index % colors.length]}20`,
                borderWidth: 2,
                tension: 0.4,
                fill: false
            }));

            // Use labels from first volume (all should have same timestamps)
            const labels = Object.values(volumes)[0]?.labels || [];

            // Destroy existing chart
            if (this.charts.disk) {
                this.charts.disk.destroy();
            }

            // Create chart
            this.charts.disk = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: labels,
                    datasets: datasets
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    interaction: {
                        mode: 'index',
                        intersect: false
                    },
                    plugins: {
                        legend: {
                            display: true,
                            position: 'top'
                        },
                        tooltip: {
                            enabled: true,
                            mode: 'index',
                            callbacks: {
                                label: function(context) {
                                    return `${context.dataset.label}: ${context.parsed.y.toFixed(1)}%`;
                                }
                            }
                        }
                    },
                    scales: {
                        x: {
                            display: true,
                            title: {
                                display: true,
                                text: 'Time'
                            },
                            ticks: {
                                maxTicksLimit: 12
                            }
                        },
                        y: {
                            display: true,
                            title: {
                                display: true,
                                text: 'Disk Usage (%)'
                            },
                            min: 0,
                            max: 100
                        }
                    }
                }
            });

            console.log(`Disk chart created with ${data.metrics.length} data points`);
        } catch (error) {
            console.error('Failed to create disk chart:', error);
        }
    }

    /**
     * Create library growth chart
     */
    async createLibraryChart() {
        try {
            const data = await this.apiClient.getLibraryHistory(this.currentTimeRange);

            const ctx = document.getElementById('library-chart');
            if (!ctx) return;

            // Prepare data
            const labels = data.metrics.map(m => this.formatTimestamp(m.timestamp));
            const movieData = data.metrics.map(m => m.movie_count);
            const seriesData = data.metrics.map(m => m.series_count);
            const episodeData = data.metrics.map(m => m.episode_count);

            // Destroy existing chart
            if (this.charts.library) {
                this.charts.library.destroy();
            }

            // Create chart
            this.charts.library = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: labels,
                    datasets: [
                        {
                            label: 'Movies',
                            data: movieData,
                            borderColor: '#3b82f6',
                            backgroundColor: 'rgba(59, 130, 246, 0.1)',
                            borderWidth: 2,
                            tension: 0.4
                        },
                        {
                            label: 'TV Series',
                            data: seriesData,
                            borderColor: '#10b981',
                            backgroundColor: 'rgba(16, 185, 129, 0.1)',
                            borderWidth: 2,
                            tension: 0.4
                        },
                        {
                            label: 'Episodes',
                            data: episodeData,
                            borderColor: '#f59e0b',
                            backgroundColor: 'rgba(245, 158, 11, 0.1)',
                            borderWidth: 2,
                            tension: 0.4
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    interaction: {
                        mode: 'index',
                        intersect: false
                    },
                    plugins: {
                        legend: {
                            display: true,
                            position: 'top'
                        },
                        tooltip: {
                            enabled: true,
                            mode: 'index'
                        }
                    },
                    scales: {
                        x: {
                            display: true,
                            title: {
                                display: true,
                                text: 'Time'
                            },
                            ticks: {
                                maxTicksLimit: 12
                            }
                        },
                        y: {
                            display: true,
                            title: {
                                display: true,
                                text: 'Count'
                            },
                            beginAtZero: true
                        }
                    }
                }
            });

            console.log(`Library chart created with ${data.metrics.length} data points`);
        } catch (error) {
            console.error('Failed to create library chart:', error);
        }
    }

    /**
     * Refresh all charts with current time range
     */
    async refreshAllCharts() {
        console.log(`Refreshing charts for ${this.currentTimeRange} hours...`);
        await Promise.all([
            this.createDownloadChart(),
            this.createDiskChart(),
            this.createLibraryChart()
        ]);
    }

    /**
     * Start auto-refresh timer
     */
    startAutoRefresh() {
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
        }

        // Refresh every 2 minutes
        this.refreshInterval = setInterval(() => {
            this.refreshAllCharts();
        }, 120000);

        console.log('Chart auto-refresh started (2 minute interval)');
    }

    /**
     * Stop auto-refresh timer
     */
    stopAutoRefresh() {
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
            this.refreshInterval = null;
            console.log('Chart auto-refresh stopped');
        }
    }

    /**
     * Format ISO timestamp for chart labels
     * @param {string} timestamp - ISO 8601 timestamp
     * @returns {string} Formatted timestamp
     */
    formatTimestamp(timestamp) {
        const date = new Date(timestamp);

        if (this.currentTimeRange <= 24) {
            // Show time for 24 hours or less
            return date.toLocaleTimeString('en-US', {
                hour: '2-digit',
                minute: '2-digit',
                hour12: false
            });
        } else {
            // Show date and time for longer ranges
            return date.toLocaleString('en-US', {
                month: 'short',
                day: 'numeric',
                hour: '2-digit',
                minute: '2-digit',
                hour12: false
            });
        }
    }

    /**
     * Export chart as image
     * @param {string} chartId - Chart identifier
     */
    exportChart(chartId) {
        const chart = this.charts[chartId];
        if (!chart) {
            console.error(`Chart ${chartId} not found`);
            return;
        }

        const url = chart.toBase64Image();
        const link = document.createElement('a');
        link.download = `${chartId}-chart.png`;
        link.href = url;
        link.click();
    }

    /**
     * Destroy all charts and clean up
     */
    destroy() {
        this.stopAutoRefresh();

        Object.values(this.charts).forEach(chart => {
            if (chart) chart.destroy();
        });

        this.charts = {};
        console.log('ChartManager destroyed');
    }
}

// Export ChartManager
window.ChartManager = ChartManager;

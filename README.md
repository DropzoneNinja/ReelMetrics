# Media Stats Monitor

A real-time monitoring dashboard for SABNZBD downloads, disk usage, and Jellyfin media library statistics.

![Dashboard Preview](docs/images/dashboard-preview.png)

## Features

### Real-time Monitoring
- **Download Statistics** - Monitor SABNZBD download speed, queue size, and time remaining
- **Disk Usage** - Track disk space usage across multiple volumes with visual warnings
- **Media Library Stats** - View Jellyfin library counts (movies, TV series, episodes)

### Historical Data Visualization
- **Download Speed Charts** - Time-series graphs of download performance
- **Disk Usage Trends** - Track disk space consumption over time
- **Library Growth** - Visualize media library growth
- **Time Range Selection** - View data for 24 hours, 7 days, or 30 days

### Scheduled Collection
- **Automatic Data Collection** - Background jobs collect metrics at configurable intervals
- **Data Retention** - Automatic cleanup of old metrics (default: 30 days)
- **Persistent Storage** - SQLite database for reliable data storage

### User Interface
- **Responsive Design** - Works on desktop and mobile devices
- **Real-time Updates** - Dashboard auto-refreshes every 10 seconds
- **Authentication** - HTTP Basic Authentication for security
- **Status Indicators** - Visual indicators for connection health

## Quick Start

### One-Line Installation

```bash
curl -fsSL https://raw.githubusercontent.com/DropzoneNinja/ReelMetrics/main/install.sh | bash
```

### Manual Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/DropzoneNinja/ReelMetrics.git
   cd ReelMetrics
   ```

2. **Create a virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure the application:**
   ```bash
   nano deployment/config/config.yaml
   ```

5. **Initialize the database:**
   ```bash
   python3 -m backend.src.models.database init data/metrics.db
   ```

6. **Start the server:**
   ```bash
   python3 -m backend.src.server
   ```

   Or use the convenience script:
   ```bash
   ./start.sh
   ```

7. **Access the dashboard:**
   ```
   http://localhost:8080
   ```

   Default credentials:
   - Username: `admin`
   - Password: `admin123`

## Configuration

The configuration file is located at `deployment/config/config.yaml`. You must configure the following:

### SABNZBD Configuration
```yaml
sabnzbd:
  base_url: http://your-sabnzbd-host:8080
  api_key: your-api-key-here
```

To get your SABNZBD API key:
1. Go to SABNZBD web interface
2. Navigate to Config → General
3. Copy the API Key

### Jellyfin Configuration
```yaml
jellyfin:
  base_url: http://your-jellyfin-host:8096
  api_key: your-api-key-here
```

To get your Jellyfin API key:
1. Go to Jellyfin Dashboard
2. Navigate to Advanced → API Keys
3. Create a new API key

### Disk Monitoring
```yaml
disk:
  monitored_volumes:
    - /path/to/volume1
    - /path/to/volume2
```

### Collection Intervals
```yaml
collection:
  download_interval_seconds: 30   # SABNZBD polling (10-300 seconds)
  disk_interval_minutes: 5        # Disk usage check (1-60 minutes)
  library_interval_minutes: 5     # Jellyfin library scan (1-60 minutes)
```

### Authentication
```yaml
auth:
  username: admin
  password: change-this-password
```

**Important:** Change the default password before deploying to production!

### Data Retention
```yaml
database:
  retention_days: 30  # Keep metrics for 30 days
```

## Architecture

### Backend
- **Framework:** FastAPI
- **Server:** Uvicorn with auto-reload
- **Database:** SQLite3
- **Scheduler:** APScheduler
- **Authentication:** HTTP Basic Auth with Passlib

### Frontend
- **Pure HTML/CSS/JavaScript** - No build step required
- **Chart.js** - For historical data visualization
- **Responsive Design** - Mobile-friendly interface

### Project Structure
```
ReelMetrics/
├── backend/
│   └── src/
│       ├── api/           # REST API routes
│       ├── collectors/    # Data collectors
│       ├── models/        # Database models
│       ├── config.py      # Configuration management
│       ├── scheduler.py   # Job scheduling
│       └── server.py      # FastAPI application
├── frontend/
│   ├── css/              # Stylesheets
│   ├── js/               # JavaScript modules
│   └── index.html        # Main dashboard
├── deployment/
│   └── config/           # Configuration files
├── data/                 # Database files (gitignored)
├── logs/                 # Log files (gitignored)
├── install.sh            # Remote installation script
├── start.sh              # Quick start script
└── requirements.txt      # Python dependencies
```

## API Endpoints

### Health Check
```
GET /api/v1/health
```

### Current Metrics
```
GET /api/v1/metrics/current
```

Returns current download, disk, and library metrics.

### Historical Data
```
GET /api/v1/metrics/history/download?hours=24
GET /api/v1/metrics/history/disk?hours=24&volume=/path
GET /api/v1/metrics/history/library?hours=24
```

Query parameters:
- `hours` (optional): Time range in hours (1-720, default: 24)
- `volume` (optional, disk only): Filter by volume path

## Deployment

### Systemd Service

The installation script can optionally create a systemd service. To manually create the service:

1. Create service file:
   ```bash
   sudo nano /etc/systemd/system/media-stats-monitor.service
   ```

2. Add configuration:
   ```ini
   [Unit]
   Description=Media Stats Monitor
   After=network.target

   [Service]
   Type=simple
   User=your-username
   WorkingDirectory=/path/to/ReelMetrics
   Environment="PATH=/path/to/ReelMetrics/venv/bin"
   ExecStart=/path/to/ReelMetrics/venv/bin/python3 -m backend.src.server
   Restart=always
   RestartSec=10

   [Install]
   WantedBy=multi-user.target
   ```

3. Enable and start:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable media-stats-monitor
   sudo systemctl start media-stats-monitor
   ```

4. Check status:
   ```bash
   sudo systemctl status media-stats-monitor
   sudo journalctl -u media-stats-monitor -f
   ```

### Proxmox LXC Container

1. Create Ubuntu LXC container in Proxmox
2. SSH into the container
3. Run the installation script:
   ```bash
   curl -fsSL https://raw.githubusercontent.com/DropzoneNinja/ReelMetrics/main/install.sh | bash
   ```

### Docker (Coming Soon)

Docker support is planned for a future release.

## Development

### Running in Development Mode

```bash
# Activate virtual environment
source venv/bin/activate

# Run with auto-reload
python3 -m backend.src.server
```

The server will automatically reload when code changes are detected.

### Development Tools

When running on localhost, development tools are available via the browser console:

```javascript
// Clear stored credentials
devTools.clearCredentials()

// Force refresh dashboard
devTools.refresh()

// Test API connection
devTools.testConnection()

// Get current metrics
devTools.getMetrics()

// Change refresh interval (milliseconds)
devTools.setRefreshInterval(5000)
```

### Running Tests

```bash
# Install development dependencies
pip install -r requirements.txt

# Run tests
pytest

# Run with coverage
pytest --cov=backend --cov-report=html
```

## Troubleshooting

### Server Won't Start

1. **Check Python version:**
   ```bash
   python3 --version  # Should be 3.9 or higher
   ```

2. **Check virtual environment:**
   ```bash
   which python3  # Should point to venv/bin/python3
   ```

3. **Check dependencies:**
   ```bash
   pip list
   ```

### No Data Showing

1. **Check collector logs:**
   ```bash
   tail -f logs/media-stats.log
   ```

2. **Verify API connectivity:**
   ```bash
   # Test SABNZBD
   curl -H "X-API-Key: YOUR_KEY" "http://your-sabnzbd:8080/api?mode=queue"

   # Test Jellyfin
   curl -H "X-Emby-Token: YOUR_KEY" "http://your-jellyfin:8096/Items/Counts"
   ```

3. **Check database:**
   ```bash
   sqlite3 data/metrics.db "SELECT COUNT(*) FROM download_metrics;"
   ```

### Jellyfin Stats Not Updating

Jellyfin stats are collected every 5 minutes (by default). Wait for the first collection cycle to complete. You can check the logs to see when the next collection will run.

### Port Already in Use

If port 8080 is already in use, you can change it in `deployment/config/config.yaml`:

```yaml
server:
  port: 8081  # Use a different port
```

## Security

### Authentication

The application uses HTTP Basic Authentication. **Change the default credentials** before deploying to production!

### Network Security

- The application binds to `0.0.0.0` by default (all interfaces)
- Consider using a reverse proxy (nginx, Caddy) with HTTPS
- Implement firewall rules to restrict access
- Use strong passwords and consider implementing 2FA in the future

### API Keys

- Store API keys securely in the configuration file
- Never commit API keys to version control
- Rotate API keys periodically

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## Support

If you encounter any issues or have questions:

- Open an issue on GitHub
- Check the [Troubleshooting](#troubleshooting) section
- Review the logs at `logs/media-stats.log`

## Acknowledgments

- **FastAPI** - Modern web framework for Python
- **Chart.js** - Beautiful JavaScript charts
- **APScheduler** - Advanced Python scheduler
- **SABNZBD** - The best Usenet binary downloader
- **Jellyfin** - The free software media system

## Roadmap

- [ ] Docker support
- [ ] Multi-user support with roles
- [ ] Email/webhook notifications for alerts
- [ ] More data sources (Radarr, Sonarr, etc.)
- [ ] Custom dashboard layouts
- [ ] Export data to CSV/JSON
- [ ] Mobile app

---

**Made with ❤️ for the self-hosting community**

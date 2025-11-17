# Quickstart Guide: Media Stats Monitor

**Feature**: 001-media-stats-monitor
**Last Updated**: 2025-11-17

## Overview

This guide walks you through deploying the Media Stats Monitor application in a Proxmox LXC container, from initial setup to accessing the dashboard.

**Estimated Time**: 15 minutes

---

## Prerequisites

- Proxmox VE 7.x or later
- Running SABNZBD instance (with API enabled)
- Running Jellyfin instance (with API access)
- Basic Linux command-line knowledge

---

## Step 1: Create LXC Container

### 1.1 Download Debian Template (if not already available)

```bash
# On Proxmox host
pveam update
pveam download local debian-12-standard_12.0-1_amd64.tar.zst
```

### 1.2 Create Container

```bash
# Create container with ID 100 (adjust as needed)
pct create 100 local:vztmpl/debian-12-standard_12.0-1_amd64.tar.zst \
  --hostname media-stats \
  --memory 512 \
  --cores 1 \
  --rootfs local-lxc:8 \
  --net0 name=eth0,bridge=vmbr0,ip=dhcp \
  --features nesting=1 \
  --unprivileged 1 \
  --password
```

**Notes:**
- Adjust container ID (100) if already in use
- 512MB RAM is sufficient for monitoring workload
- 8GB rootfs provides ample space for OS + application
- Set a strong password when prompted

### 1.3 Start Container

```bash
pct start 100
```

### 1.4 Enter Container

```bash
pct enter 100
```

---

## Step 2: Install Dependencies

### 2.1 Update System

```bash
apt update && apt upgrade -y
```

### 2.2 Install Python and Tools

```bash
apt install -y \
  python3 \
  python3-pip \
  python3-venv \
  git \
  sqlite3
```

### 2.3 Verify Installation

```bash
python3 --version  # Should be 3.11+
sqlite3 --version  # Should be 3.x
```

---

## Step 3: Deploy Application

### 3.1 Create Application Directory

```bash
mkdir -p /opt/media-stats
cd /opt/media-stats
```

### 3.2 Clone Repository (or copy files)

```bash
# If using git
git clone https://github.com/your-org/ReelMetrics.git .

# OR manually copy files via scp/rsync
# scp -r ./ReelMetrics/* root@container-ip:/opt/media-stats/
```

### 3.3 Create Python Virtual Environment

```bash
python3 -m venv /opt/media-stats/venv
source /opt/media-stats/venv/bin/activate
```

### 3.4 Install Python Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Expected dependencies** (from research):
- fastapi
- uvicorn
- apscheduler
- requests
- psutil
- pytest (dev)
- mypy (dev)

---

## Step 4: Configure Application

### 4.1 Create Configuration File

```bash
cp deployment/config/config.example.yaml deployment/config/config.yaml
```

### 4.2 Edit Configuration

```bash
nano deployment/config/config.yaml
```

**Example configuration:**
```yaml
# SABNZBD Configuration
sabnzbd:
  host: 192.168.1.100  # Your SABNZBD server IP
  port: 8080
  api_key: "YOUR_SABNZBD_API_KEY"  # From SABNZBD Config > General > Security

# Jellyfin Configuration
jellyfin:
  base_url: "http://192.168.1.101:8096"  # Your Jellyfin server URL
  api_key: "YOUR_JELLYFIN_API_KEY"  # From Jellyfin Admin Dashboard > API Keys

# Disk Monitoring
disk:
  monitored_volumes:
    - /mnt/media
    - /mnt/downloads

# Collection Intervals (in seconds/minutes)
collection:
  download_interval_seconds: 30
  disk_interval_minutes: 5
  library_interval_minutes: 5

# Web Server
server:
  host: 0.0.0.0
  port: 8080

# Authentication (Basic Auth)
auth:
  username: admin
  password: changeme  # CHANGE THIS!

# Database
database:
  path: /opt/media-stats/data/metrics.db
```

**Save and exit:** Ctrl+X, Y, Enter

### 4.3 Create Data Directory

```bash
mkdir -p /opt/media-stats/data
mkdir -p /opt/media-stats/logs
```

---

## Step 5: Initialize Database

```bash
source /opt/media-stats/venv/bin/activate
python3 -m backend.src.models.database init
```

**Expected output:**
```
Creating database schema...
✓ download_metrics table created
✓ disk_metrics table created
✓ library_stats table created
✓ config table created
Database initialized successfully
```

---

## Step 6: Test Configuration

### 6.1 Validate API Connections

```bash
python3 -m backend.src.collectors.sabnzbd test
python3 -m backend.src.collectors.jellyfin test
```

**Expected output:**
```
Testing SABNZBD connection...
✓ Connected to SABNZBD at 192.168.1.100:8080
✓ API key validated

Testing Jellyfin connection...
✓ Connected to Jellyfin at http://192.168.1.101:8096
✓ API key validated
✓ Found 1247 movies, 48 series, 3456 episodes
```

**If errors occur:**
- Verify network connectivity: `ping <host>`
- Check API keys are correct
- Ensure SABNZBD/Jellyfin are running

---

## Step 7: Create Systemd Service

### 7.1 Create Service File

```bash
cat > /etc/systemd/system/media-stats.service <<'EOF'
[Unit]
Description=Media Stats Monitor
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/media-stats
Environment="PATH=/opt/media-stats/venv/bin"
ExecStart=/opt/media-stats/venv/bin/python -m uvicorn backend.src.server:app --host 0.0.0.0 --port 8080
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
```

### 7.2 Enable and Start Service

```bash
systemctl daemon-reload
systemctl enable media-stats
systemctl start media-stats
```

### 7.3 Check Service Status

```bash
systemctl status media-stats
```

**Expected output:**
```
● media-stats.service - Media Stats Monitor
   Loaded: loaded (/etc/systemd/system/media-stats.service)
   Active: active (running) since ...
```

**View logs:**
```bash
journalctl -u media-stats -f
```

---

## Step 8: Access Dashboard

### 8.1 Get Container IP Address

```bash
ip addr show eth0 | grep inet
```

**Example output:** `192.168.1.150`

### 8.2 Open Dashboard in Browser

Navigate to: `http://192.168.1.150:8080`

**Login with credentials from config.yaml:**
- Username: `admin`
- Password: `changeme` (or your custom password)

### 8.3 Verify Metrics Display

You should see:
- ✅ Download speed (may show 0 if no active downloads)
- ✅ Disk utilization with warning indicators
- ✅ Media library counts (movies, series, episodes)
- ✅ Historical graphs (empty initially, will populate over time)

---

## Step 9: Configure Firewall (Optional)

### 9.1 Proxmox Firewall (if enabled)

```bash
# On Proxmox host
pct set 100 -net0 name=eth0,bridge=vmbr0,ip=dhcp,firewall=1

# Add firewall rule for port 8080
pvesh create /nodes/$(hostname)/lxc/100/firewall/rules \
  -type in \
  -action ACCEPT \
  -proto tcp \
  -dport 8080 \
  -comment "Media Stats Dashboard"
```

### 9.2 Container Firewall (ufw)

```bash
# Inside container
apt install -y ufw
ufw allow 8080/tcp
ufw enable
```

---

## Step 10: Verify Metric Collection

### 10.1 Wait 1 Minute

Allow background collectors to run at least once.

### 10.2 Check Database

```bash
sqlite3 /opt/media-stats/data/metrics.db \
  "SELECT COUNT(*) FROM download_metrics;"
```

**Expected:** At least 1-2 records

### 10.3 Check API Endpoint

```bash
curl -u admin:changeme http://localhost:8080/api/v1/metrics/current | jq
```

**Expected JSON response with current metrics**

---

## Troubleshooting

### Service Won't Start

**Check logs:**
```bash
journalctl -u media-stats -n 50
```

**Common issues:**
- Python module not found: Reinstall dependencies
- Port already in use: Change port in config
- Permission denied: Check file ownership

### No Metrics Displayed

**Check collector status:**
```bash
curl -u admin:changeme http://localhost:8080/api/v1/health | jq
```

**Verify API keys:**
```bash
python3 -m backend.src.collectors.sabnzbd test
python3 -m backend.src.collectors.jellyfin test
```

### Dashboard Not Accessible

**Check service is running:**
```bash
systemctl status media-stats
netstat -tlnp | grep 8080
```

**Verify container network:**
```bash
ip addr
ping 8.8.8.8  # Test outbound connectivity
```

---

## Next Steps

### 1. Secure the Application

**Change default password:**
```bash
nano /opt/media-stats/deployment/config/config.yaml
# Update auth.password
systemctl restart media-stats
```

**Enable HTTPS (optional):**
- Install nginx as reverse proxy
- Configure SSL certificate (Let's Encrypt)

### 2. Configure Backup

```bash
# Add to crontab
crontab -e

# Daily backup at 3 AM
0 3 * * * /opt/media-stats/deployment/scripts/backup-db.sh
```

### 3. Monitor Resource Usage

```bash
# Check CPU and memory
htop

# Check disk space
df -h /opt/media-stats
```

### 4. Update Application

```bash
cd /opt/media-stats
git pull
source venv/bin/activate
pip install --upgrade -r requirements.txt
systemctl restart media-stats
```

---

## Quick Reference

### Important Paths

| Path | Purpose |
|------|---------|
| `/opt/media-stats/` | Application root |
| `/opt/media-stats/venv/` | Python virtual environment |
| `/opt/media-stats/data/metrics.db` | SQLite database |
| `/opt/media-stats/deployment/config/config.yaml` | Configuration file |
| `/etc/systemd/system/media-stats.service` | Systemd service |

### Useful Commands

```bash
# Service management
systemctl status media-stats
systemctl restart media-stats
systemctl stop media-stats

# View logs
journalctl -u media-stats -f

# Database access
sqlite3 /opt/media-stats/data/metrics.db

# Test collectors
python3 -m backend.src.collectors.sabnzbd test
python3 -m backend.src.collectors.jellyfin test
```

---

## Support

For issues or questions:
1. Check logs: `journalctl -u media-stats -f`
2. Verify configuration: Review config.yaml
3. Test API connections: Run collector tests
4. Review documentation: See [README.md](../../../README.md)

---

**Congratulations!** 🎉

Your Media Stats Monitor is now running and collecting metrics.

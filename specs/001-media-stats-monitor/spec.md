# Feature Specification: Media Stats Monitor

**Feature Branch**: `001-media-stats-monitor`
**Created**: 2025-11-17
**Status**: Draft
**Input**: User description: "Build a web based application that will monitor some stats in SABNZBD and Proxmox. It will run as a LXC container and be available as a webapp. It will display several stats including: Download speed, utilisation of disk space, a graph, how many movies, how many series and how many episodes"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Real-time Download Monitoring (Priority: P1)

A media server administrator needs to monitor active downloads from SABNZBD to track download progress and ensure the download client is operating normally.

**Why this priority**: This is the core monitoring function. Download speed and status are the most time-sensitive metrics that require frequent checking. This delivers immediate value by providing visibility into download operations.

**Independent Test**: Can be fully tested by starting a download in SABNZBD, accessing the monitoring dashboard, and verifying that current download speed and active download information are displayed and update in real-time.

**Acceptance Scenarios**:

1. **Given** SABNZBD is actively downloading files, **When** user accesses the dashboard, **Then** current download speed is displayed in MB/s or KB/s
2. **Given** SABNZBD has items in the download queue, **When** user views the dashboard, **Then** queue size and estimated completion time are shown
3. **Given** download speed changes in SABNZBD, **When** user watches the dashboard, **Then** displayed speed updates within 10 seconds
4. **Given** SABNZBD is idle with no active downloads, **When** user views the dashboard, **Then** download speed shows as 0 or "Idle"

---

### User Story 2 - Disk Space Monitoring (Priority: P2)

A media server administrator needs to monitor disk space utilization to ensure sufficient storage is available for downloads and media library, preventing out-of-space errors.

**Why this priority**: Disk space monitoring is critical for operational health but less time-sensitive than download monitoring. Running out of disk space can cause download failures and service interruptions.

**Independent Test**: Can be tested by accessing the dashboard and verifying that disk utilization percentages and available space are accurately displayed for configured storage locations.

**Acceptance Scenarios**:

1. **Given** storage volumes have varying levels of usage, **When** user accesses the dashboard, **Then** disk utilization is displayed as percentage used and available space in GB/TB
2. **Given** disk usage crosses a threshold (e.g., 80% full), **When** user views the dashboard, **Then** a visual warning indicator is displayed
3. **Given** multiple storage volumes are monitored, **When** user views the dashboard, **Then** each volume's utilization is shown separately with clear labels
4. **Given** disk space changes due to new files, **When** user refreshes or waits for auto-update, **Then** displayed utilization reflects current state within 30 seconds

---

### User Story 3 - Media Library Statistics (Priority: P3)

A media server administrator wants to view their media library growth and composition to understand collection size and track library expansion over time.

**Why this priority**: Media library statistics are useful for tracking collection growth but are not time-sensitive. These metrics change infrequently (only when new media is added) and serve more as informational metrics than operational monitoring.

**Independent Test**: Can be tested by accessing the dashboard and verifying that counts for movies, TV series, and episodes are displayed and match the actual media library content from Jellyfin via its RESTful API.

**Acceptance Scenarios**:

1. **Given** a media library exists with movies and TV shows, **When** user accesses the dashboard, **Then** total count of movies is displayed
2. **Given** a media library contains TV series, **When** user views the dashboard, **Then** total count of TV series and total count of episodes are displayed separately
3. **Given** new media is added to the library, **When** user refreshes the dashboard or waits for scheduled update, **Then** counts are updated to reflect new additions within 5 minutes
4. **Given** media library is being scanned or updated, **When** user views the dashboard, **Then** a "syncing" or "updating" indicator is shown

---

### User Story 4 - Historical Trend Visualization (Priority: P4)

A media server administrator wants to view historical trends of download speed and disk usage over time to identify patterns, plan capacity, and troubleshoot performance issues.

**Why this priority**: Historical graphs provide valuable insights for capacity planning and troubleshooting but are not essential for basic monitoring. This is an enhancement that adds analytical capability beyond real-time monitoring.

**Independent Test**: Can be tested by accessing the dashboard, selecting different time ranges, and verifying that line graphs display historical data for download speed and disk usage with accurate timestamps and values.

**Acceptance Scenarios**:

1. **Given** system has been collecting metrics for at least 24 hours, **When** user views the dashboard, **Then** a graph displays download speed over the last 24 hours
2. **Given** historical disk usage data exists, **When** user views the dashboard, **Then** a graph displays disk utilization trends over the last 7 days
3. **Given** user wants to see different time ranges, **When** user selects a time range (24h, 7d, 30d), **Then** graph updates to display data for selected period
4. **Given** user hovers over or clicks a point on the graph, **When** interacting with the graph, **Then** exact timestamp and value are displayed

---

### Edge Cases

- What happens when SABNZBD is unreachable or offline? (System should display "Unable to connect" status instead of failing or showing stale data)
- What happens when Proxmox API is unavailable? (System should show last known values with a "data may be outdated" warning)
- How does the system handle initial state before any data has been collected? (Display "No data available yet" with expected time for first data collection)
- What happens when media library scan is in progress? (Show "Scanning..." indicator and display last known counts)
- How does the system behave when multiple browser tabs are open? (All tabs should display same real-time data without conflicts)
- What happens when historical data exceeds retention period? (Older data should be automatically purged after 30 days to prevent unbounded growth)

## Requirements *(mandatory)*

### Functional Requirements

**SABNZBD Integration:**
- **FR-001**: System MUST connect to SABNZBD API to retrieve current download statistics
- **FR-002**: System MUST display current download speed with appropriate units (B/s, KB/s, MB/s, GB/s)
- **FR-003**: System MUST display queue size and estimated completion time when downloads are active
- **FR-004**: System MUST handle SABNZBD connection failures gracefully and display appropriate error messages

**Disk Space Monitoring:**
- **FR-005**: System MUST monitor disk utilization for SABNZBD download location and completed media storage location
- **FR-006**: System MUST display disk usage as both percentage used and absolute values (used/total in GB or TB)
- **FR-007**: System MUST provide visual indicators (color coding or icons) when disk usage exceeds warning threshold (80%) and critical threshold (90%)
- **FR-008**: System MUST support monitoring multiple storage volumes independently

**Media Library Statistics:**
- **FR-009**: System MUST connect to Jellyfin API using API key authentication to retrieve media library statistics
- **FR-010**: System MUST retrieve and display total count of movies in the media library from Jellyfin
- **FR-011**: System MUST retrieve and display total count of TV series in the media library from Jellyfin
- **FR-012**: System MUST retrieve and display total count of TV episodes in the media library from Jellyfin
- **FR-013**: System MUST update media library counts at regular intervals (recommended: every 5 minutes)
- **FR-014**: System MUST handle Jellyfin connection failures gracefully and display appropriate error messages

**Historical Data & Graphs:**
- **FR-015**: System MUST collect and store download speed metrics at regular intervals (recommended: every 30 seconds)
- **FR-016**: System MUST collect and store disk utilization metrics at regular intervals (recommended: every 5 minutes)
- **FR-017**: System MUST display line graphs showing historical download speed over selectable time periods (24h, 7d, 30d)
- **FR-018**: System MUST display line graphs showing historical disk utilization over selectable time periods (24h, 7d, 30d)
- **FR-019**: System MUST automatically purge historical data older than 30 days to prevent unbounded storage growth

**Web Interface:**
- **FR-020**: System MUST provide a web-based dashboard accessible via standard web browsers
- **FR-021**: Dashboard MUST auto-refresh real-time metrics every 10 seconds without full page reload
- **FR-022**: Dashboard MUST be responsive and functional on desktop and mobile devices
- **FR-023**: System MUST require authentication before displaying monitoring data (single-user basic authentication assumed)

**Deployment:**
- **FR-024**: System MUST be deployable as an LXC container in Proxmox environment
- **FR-025**: System MUST expose web interface on a configurable port (default: 8080)
- **FR-026**: System MUST support configuration via environment variables or configuration file for API endpoints, credentials, and monitoring settings

### Key Entities

- **Download Metric**: Represents a snapshot of SABNZBD download statistics at a point in time. Attributes: timestamp, download speed (bytes/sec), queue size, queue ETA, connection status.

- **Disk Metric**: Represents disk utilization for a storage volume at a point in time. Attributes: timestamp, volume name/path, total capacity (bytes), used space (bytes), available space (bytes), utilization percentage.

- **Media Library Statistics**: Represents current state of the media library. Attributes: timestamp, total movies count, total series count, total episodes count, last scan time.

- **Dashboard Configuration**: Represents user preferences and system settings. Attributes: SABNZBD API endpoint, SABNZBD API key, monitored disk volumes, media library source configuration, refresh intervals, data retention period, authentication credentials.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can view current SABNZBD download speed within 2 seconds of accessing the dashboard
- **SC-002**: Dashboard displays updated metrics within 10 seconds of changes occurring in SABNZBD or disk usage
- **SC-003**: Users can accurately identify when disk usage approaches capacity thresholds (80% and 90%) through visual indicators
- **SC-004**: System successfully displays media library counts that match actual library content with less than 5-minute lag
- **SC-005**: Historical graphs display at least 24 hours of data with readable timestamps and accurate values
- **SC-006**: Dashboard loads completely in under 3 seconds on standard broadband connection
- **SC-007**: System remains operational and recovers gracefully when SABNZBD is temporarily unreachable, displaying appropriate status within 30 seconds
- **SC-008**: Users can access the dashboard from mobile devices and view all critical metrics without horizontal scrolling
- **SC-009**: System can be deployed and configured in an LXC container in under 15 minutes by following provided documentation

## Assumptions

The following assumptions have been made based on reasonable defaults for this type of monitoring application:

1. **Authentication**: Single-user basic authentication is sufficient. The application will be deployed on a private network or behind VPN, so advanced authentication (OAuth, SSO) is not required.

2. **Disk Monitoring Scope**: The system will monitor the storage volume(s) where SABNZBD downloads are stored and where the completed media library resides. Specific volumes will be configurable.

3. **Data Retention**: Historical metrics will be retained for 30 days, which is standard for operational monitoring tools and provides sufficient data for trend analysis without excessive storage requirements.

4. **Refresh Rates**: Real-time metrics (download speed) update every 10 seconds; less time-sensitive metrics (disk usage, library counts) update every 5 minutes. These intervals balance freshness with API/system load.

5. **SABNZBD Access**: The application will have network access to SABNZBD API and necessary API keys will be provided during configuration.

6. **Proxmox Integration**: For disk space monitoring, the application will either run with permissions to read disk utilization from the host system or will receive this information via Proxmox API.

7. **Media Library Source**: The application will integrate with Jellyfin media server via its RESTful API. This provides accurate media counts and metadata. The application will require Jellyfin API endpoint URL and API key for authentication.

8. **Deployment Environment**: The LXC container will run on Proxmox VE 7.x or later with standard network configuration and internet access for package installation during setup.

9. **Browser Support**: Modern evergreen browsers (Chrome, Firefox, Safari, Edge) within the last 2 major versions are supported. Legacy browser support (IE11) is not required.

10. **Time Zone**: All timestamps will be displayed in the server's local time zone or configurable by user.

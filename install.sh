#!/bin/bash
################################################################################
# Media Stats Monitor - Remote Installation Script
#
# This script can be run directly from GitHub:
# curl -fsSL https://raw.githubusercontent.com/YOUR_USERNAME/ReelMetrics/main/install.sh | bash
#
# Or download and run:
# wget https://raw.githubusercontent.com/YOUR_USERNAME/ReelMetrics/main/install.sh
# chmod +x install.sh
# ./install.sh
################################################################################

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
REPO_URL="https://github.com/YOUR_USERNAME/ReelMetrics.git"
INSTALL_DIR="$HOME/ReelMetrics"
PYTHON_MIN_VERSION="3.9"

################################################################################
# Helper Functions
################################################################################

print_header() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}  Media Stats Monitor - Installation${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""
}

print_step() {
    echo -e "${GREEN}==>${NC} $1"
}

print_error() {
    echo -e "${RED}ERROR:${NC} $1" >&2
}

print_warning() {
    echo -e "${YELLOW}WARNING:${NC} $1"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

check_command() {
    if command -v "$1" &> /dev/null; then
        return 0
    else
        return 1
    fi
}

version_compare() {
    # Returns 0 if $1 >= $2
    printf '%s\n%s\n' "$2" "$1" | sort -V -C
}

################################################################################
# Dependency Checks
################################################################################

check_dependencies() {
    print_step "Checking system dependencies..."

    local missing_deps=()

    # Check for git
    if ! check_command git; then
        missing_deps+=("git")
    fi

    # Check for Python 3
    if ! check_command python3; then
        missing_deps+=("python3")
    else
        # Check Python version
        local python_version=$(python3 --version | awk '{print $2}')
        if ! version_compare "$python_version" "$PYTHON_MIN_VERSION"; then
            print_error "Python version $python_version is too old. Minimum required: $PYTHON_MIN_VERSION"
            exit 1
        fi
        print_success "Python $python_version found"
    fi

    # Check for pip
    if ! check_command pip3; then
        missing_deps+=("python3-pip")
    fi

    # Check for curl (for API testing)
    if ! check_command curl; then
        missing_deps+=("curl")
    fi

    if [ ${#missing_deps[@]} -gt 0 ]; then
        print_error "Missing required dependencies: ${missing_deps[*]}"
        echo ""
        echo "Please install them using your package manager:"
        echo ""

        # Detect OS and provide appropriate command
        if [ -f /etc/debian_version ]; then
            echo "  sudo apt-get update"
            echo "  sudo apt-get install -y ${missing_deps[*]}"
        elif [ -f /etc/redhat-release ]; then
            echo "  sudo yum install -y ${missing_deps[*]}"
        else
            echo "  Use your system's package manager to install: ${missing_deps[*]}"
        fi
        echo ""
        exit 1
    fi

    print_success "All dependencies satisfied"
}

################################################################################
# Installation
################################################################################

clone_repository() {
    print_step "Cloning repository..."

    if [ -d "$INSTALL_DIR" ]; then
        print_warning "Installation directory already exists: $INSTALL_DIR"
        read -p "Do you want to remove it and reinstall? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            rm -rf "$INSTALL_DIR"
            print_success "Removed existing installation"
        else
            print_error "Installation cancelled"
            exit 1
        fi
    fi

    git clone "$REPO_URL" "$INSTALL_DIR"
    cd "$INSTALL_DIR"

    print_success "Repository cloned to $INSTALL_DIR"
}

setup_python_environment() {
    print_step "Setting up Python virtual environment..."

    # Create virtual environment
    python3 -m venv venv

    # Activate virtual environment
    source venv/bin/activate

    # Upgrade pip
    pip install --upgrade pip

    print_success "Virtual environment created"
}

install_dependencies() {
    print_step "Installing Python dependencies..."

    # Activate virtual environment if not already active
    if [ -z "$VIRTUAL_ENV" ]; then
        source venv/bin/activate
    fi

    # Install requirements
    pip install -r requirements.txt

    print_success "Python dependencies installed"
}

setup_directories() {
    print_step "Creating application directories..."

    # Create data directory for database
    mkdir -p data

    # Create logs directory
    mkdir -p logs

    print_success "Application directories created"
}

setup_configuration() {
    print_step "Setting up configuration..."

    # Copy default config if config.yaml doesn't exist
    if [ ! -f "deployment/config/config.yaml" ]; then
        print_error "Configuration file not found in repository"
        exit 1
    fi

    # Check if user wants to edit configuration
    echo ""
    echo "Configuration file location: deployment/config/config.yaml"
    echo ""
    echo "You need to configure the following:"
    echo "  - SABNZBD API URL and key"
    echo "  - Jellyfin API URL and key"
    echo "  - Monitored disk volumes"
    echo "  - Authentication credentials"
    echo ""
    read -p "Do you want to edit the configuration now? (y/N): " -n 1 -r
    echo

    if [[ $REPLY =~ ^[Yy]$ ]]; then
        # Try to find a suitable editor
        if check_command nano; then
            nano deployment/config/config.yaml
        elif check_command vi; then
            vi deployment/config/config.yaml
        else
            print_warning "No text editor found. Please edit deployment/config/config.yaml manually."
        fi
    else
        print_warning "Configuration not edited. Please edit deployment/config/config.yaml before starting the server."
    fi

    print_success "Configuration setup complete"
}

initialize_database() {
    print_step "Initializing database..."

    # Activate virtual environment if not already active
    if [ -z "$VIRTUAL_ENV" ]; then
        source venv/bin/activate
    fi

    # Initialize database schema
    python3 -m backend.src.models.database init data/metrics.db

    print_success "Database initialized"
}

create_systemd_service() {
    print_step "Creating systemd service..."

    local service_file="/etc/systemd/system/media-stats-monitor.service"

    # Check if running as root or with sudo
    if [ "$EUID" -ne 0 ]; then
        print_warning "Systemd service creation requires root privileges"
        echo ""
        echo "To create a systemd service, run the following command as root:"
        echo ""
        echo "sudo bash -c 'cat > $service_file' << 'EOF'"
        cat << EOF
[Unit]
Description=Media Stats Monitor
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$INSTALL_DIR
Environment="PATH=$INSTALL_DIR/venv/bin"
ExecStart=$INSTALL_DIR/venv/bin/python3 -m backend.src.server
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
        echo "EOF"
        echo ""
        echo "Then enable and start the service:"
        echo "  sudo systemctl daemon-reload"
        echo "  sudo systemctl enable media-stats-monitor"
        echo "  sudo systemctl start media-stats-monitor"
        echo ""
        return
    fi

    # Create systemd service file
    cat > "$service_file" << EOF
[Unit]
Description=Media Stats Monitor
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$INSTALL_DIR
Environment="PATH=$INSTALL_DIR/venv/bin"
ExecStart=$INSTALL_DIR/venv/bin/python3 -m backend.src.server
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

    # Reload systemd
    systemctl daemon-reload

    # Enable service
    systemctl enable media-stats-monitor

    print_success "Systemd service created and enabled"
}

################################################################################
# Post-Installation
################################################################################

print_instructions() {
    echo ""
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}  Installation Complete!${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo ""
    echo "Installation directory: $INSTALL_DIR"
    echo ""
    echo -e "${BLUE}Next Steps:${NC}"
    echo ""
    echo "1. Configure the application:"
    echo "   cd $INSTALL_DIR"
    echo "   nano deployment/config/config.yaml"
    echo ""
    echo "2. Start the server manually:"
    echo "   cd $INSTALL_DIR"
    echo "   source venv/bin/activate"
    echo "   python3 -m backend.src.server"
    echo ""
    echo "   Or use the start script:"
    echo "   cd $INSTALL_DIR"
    echo "   ./start.sh"
    echo ""
    echo "3. Access the dashboard:"
    echo "   http://localhost:8080"
    echo "   (Or use your server's IP address)"
    echo ""
    echo "4. Default credentials:"
    echo "   Username: admin"
    echo "   Password: admin123"
    echo "   (Change these in deployment/config/config.yaml)"
    echo ""

    if [ "$EUID" -eq 0 ]; then
        echo "5. Manage the service:"
        echo "   sudo systemctl start media-stats-monitor"
        echo "   sudo systemctl stop media-stats-monitor"
        echo "   sudo systemctl status media-stats-monitor"
        echo "   sudo journalctl -u media-stats-monitor -f"
        echo ""
    fi
}

################################################################################
# Main Installation Flow
################################################################################

main() {
    print_header

    # Check if running in interactive mode
    if [ ! -t 0 ]; then
        print_warning "Running in non-interactive mode"
    fi

    # Run installation steps
    check_dependencies
    clone_repository
    setup_python_environment
    install_dependencies
    setup_directories
    setup_configuration
    initialize_database

    # Optional: Create systemd service
    read -p "Do you want to create a systemd service? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        create_systemd_service
    fi

    # Print completion message
    print_instructions
}

# Run main function
main "$@"

#!/bin/bash

#############################################################################
# OctoOwl Deployment Script
# Description: Automated deployment script for OctoOwl Telegram bot
# Usage: ./deploy.sh [docker|systemd] [options]
#############################################################################

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
APP_NAME="octoowl"
APP_DIR="/opt/$APP_NAME"
SERVICE_NAME="octoowl.service"
REPO_URL="https://github.com/yourusername/octoowl.git"  # Update this!
BRANCH="main"

# Functions
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_root() {
    if [[ $EUID -ne 0 ]]; then
        print_error "This script must be run as root (use sudo)"
        exit 1
    fi
}

check_system() {
    print_info "Checking system requirements..."

    # Check OS
    if [[ ! -f /etc/os-release ]]; then
        print_error "Cannot detect OS. /etc/os-release not found."
        exit 1
    fi

    source /etc/os-release
    print_info "Detected OS: $NAME $VERSION"

    # Check Python
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed"
        exit 1
    fi

    PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
    print_info "Python version: $PYTHON_VERSION"
}

install_dependencies() {
    print_info "Installing system dependencies..."

    if command -v apt-get &> /dev/null; then
        apt-get update
        apt-get install -y python3-pip python3-venv git curl postgresql-client redis-tools
    elif command -v yum &> /dev/null; then
        yum update -y
        yum install -y python3-pip python3-virtualenv git curl postgresql redis
    else
        print_error "Unsupported package manager"
        exit 1
    fi

    print_success "Dependencies installed"
}

create_user() {
    if id "$APP_NAME" &>/dev/null; then
        print_info "User $APP_NAME already exists"
    else
        print_info "Creating user $APP_NAME..."
        useradd -r -s /bin/bash -d "$APP_DIR" "$APP_NAME"
        print_success "User created"
    fi
}

clone_repository() {
    print_info "Cloning repository..."

    if [[ -d "$APP_DIR" ]]; then
        print_warning "Directory $APP_DIR already exists"
        read -p "Do you want to remove it and clone fresh? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            rm -rf "$APP_DIR"
        else
            print_info "Using existing directory"
            return
        fi
    fi

    git clone -b "$BRANCH" "$REPO_URL" "$APP_DIR"
    chown -R "$APP_NAME:$APP_NAME" "$APP_DIR"
    print_success "Repository cloned"
}

setup_virtualenv() {
    print_info "Setting up Python virtual environment..."

    cd "$APP_DIR"
    sudo -u "$APP_NAME" python3 -m venv venv
    sudo -u "$APP_NAME" "$APP_DIR/venv/bin/pip" install --upgrade pip
    sudo -u "$APP_NAME" "$APP_DIR/venv/bin/pip" install -r requirements.txt

    print_success "Virtual environment configured"
}

setup_directories() {
    print_info "Creating required directories..."

    mkdir -p "$APP_DIR"/{logs,cache,data,backups}
    chown -R "$APP_NAME:$APP_NAME" "$APP_DIR"
    chmod 755 "$APP_DIR"

    print_success "Directories created"
}

setup_env_file() {
    print_info "Setting up environment file..."

    if [[ ! -f "$APP_DIR/.env" ]]; then
        if [[ -f "$APP_DIR/.env.example" ]]; then
            cp "$APP_DIR/.env.example" "$APP_DIR/.env"
            print_warning "Created .env from .env.example"
            print_warning "Please edit $APP_DIR/.env with your configuration"
            read -p "Press Enter when you've updated the .env file..."
        else
            print_error ".env.example not found!"
            exit 1
        fi
    else
        print_info ".env file already exists"
    fi

    chown "$APP_NAME:$APP_NAME" "$APP_DIR/.env"
    chmod 600 "$APP_DIR/.env"
}

deploy_docker() {
    print_info "Deploying with Docker..."

    # Check if Docker is installed
    if ! command -v docker &> /dev/null; then
        print_info "Installing Docker..."
        curl -fsSL https://get.docker.com -o get-docker.sh
        sh get-docker.sh
        rm get-docker.sh
        systemctl enable docker
        systemctl start docker
    fi

    # Check if Docker Compose is installed
    if ! command -v docker-compose &> /dev/null; then
        print_info "Installing Docker Compose..."
        curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
        chmod +x /usr/local/bin/docker-compose
    fi

    cd "$APP_DIR"

    # Build and start containers
    print_info "Building Docker images..."
    docker-compose -f docker-compose.production.yml build

    print_info "Starting containers..."
    docker-compose -f docker-compose.production.yml up -d

    print_success "Docker containers started"
    print_info "Check status with: docker-compose -f docker-compose.production.yml ps"
}

deploy_systemd() {
    print_info "Deploying with systemd..."

    # Copy service file
    cp "$APP_DIR/$SERVICE_NAME" "/etc/systemd/system/$SERVICE_NAME"

    # Reload systemd
    systemctl daemon-reload

    # Enable and start service
    systemctl enable "$SERVICE_NAME"
    systemctl start "$SERVICE_NAME"

    print_success "Systemd service configured and started"
    print_info "Check status with: systemctl status $SERVICE_NAME"
    print_info "View logs with: journalctl -u $SERVICE_NAME -f"
}

setup_logrotate() {
    print_info "Setting up log rotation..."

    cat > /etc/logrotate.d/$APP_NAME <<EOF
$APP_DIR/logs/*.log {
    daily
    rotate 14
    compress
    delaycompress
    notifempty
    missingok
    create 0644 $APP_NAME $APP_NAME
    postrotate
        systemctl reload $SERVICE_NAME > /dev/null 2>&1 || true
    endscript
}
EOF

    print_success "Log rotation configured"
}

setup_backup_cron() {
    print_info "Setting up backup cron job..."

    CRON_FILE="/etc/cron.daily/$APP_NAME-backup"
    cat > "$CRON_FILE" <<'EOF'
#!/bin/bash
# Daily backup script for OctoOwl

BACKUP_DIR="/opt/octoowl/backups"
DATE=$(date +%Y%m%d_%H%M%S)

# Backup logs
tar -czf "$BACKUP_DIR/logs_$DATE.tar.gz" /opt/octoowl/logs/*.log

# Backup data
tar -czf "$BACKUP_DIR/data_$DATE.tar.gz" /opt/octoowl/data/

# Keep only last 7 days of backups
find "$BACKUP_DIR" -name "*.tar.gz" -mtime +7 -delete

# Log
echo "$(date): Backup completed" >> /opt/octoowl/logs/backup.log
EOF

    chmod +x "$CRON_FILE"
    print_success "Backup cron job configured"
}

show_status() {
    print_info "=== Deployment Status ==="
    echo ""

    if systemctl is-active --quiet "$SERVICE_NAME" 2>/dev/null; then
        print_success "Service is running"
        systemctl status "$SERVICE_NAME" --no-pager -l
    elif docker ps | grep -q "$APP_NAME"; then
        print_success "Docker containers are running"
        docker ps | grep "$APP_NAME"
    else
        print_warning "Service status unknown"
    fi
}

main() {
    DEPLOY_METHOD="${1:-docker}"

    echo ""
    print_info "=== OctoOwl Deployment Script ==="
    print_info "Deploy method: $DEPLOY_METHOD"
    echo ""

    check_root
    check_system

    install_dependencies
    create_user
    clone_repository
    setup_directories
    setup_env_file
    setup_virtualenv

    case "$DEPLOY_METHOD" in
        docker)
            deploy_docker
            ;;
        systemd)
            deploy_systemd
            setup_logrotate
            ;;
        *)
            print_error "Unknown deployment method: $DEPLOY_METHOD"
            print_info "Usage: $0 [docker|systemd]"
            exit 1
            ;;
    esac

    setup_backup_cron

    echo ""
    show_status
    echo ""
    print_success "Deployment completed!"
    print_info "Don't forget to configure your .env file at: $APP_DIR/.env"
}

# Run main function
main "$@"

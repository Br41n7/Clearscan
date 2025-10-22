#!/bin/bash

# ClearScan AI Setup Script
# This script sets up the ClearScan surgical instrument detection system

echo "========================================"
echo "ClearScan AI Setup Script"
echo "========================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Python 3.8+ is installed
check_python() {
    print_status "Checking Python installation..."
    
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
        print_status "Python $PYTHON_VERSION found"
        
        # Check if version is >= 3.8
        if python3 -c 'import sys; exit(0 if sys.version_info >= (3, 8) else 1)'; then
            print_status "Python version is compatible"
        else
            print_error "Python 3.8 or higher is required. Current version: $PYTHON_VERSION"
            exit 1
        fi
    else
        print_error "Python 3 is not installed. Please install Python 3.8 or higher."
        exit 1
    fi
}

# Create virtual environment
create_venv() {
    print_status "Creating virtual environment..."
    
    if [ ! -d "venv" ]; then
        python3 -m venv venv
        print_status "Virtual environment created"
    else
        print_warning "Virtual environment already exists"
    fi
}

# Activate virtual environment
activate_venv() {
    print_status "Activating virtual environment..."
    source venv/bin/activate
    print_status "Virtual environment activated"
}

# Upgrade pip
upgrade_pip() {
    print_status "Upgrading pip..."
    pip install --upgrade pip
}

# Install Python dependencies
install_dependencies() {
    print_status "Installing Python dependencies..."
    
    if [ -f "requirements.txt" ]; then
        pip install -r requirements.txt
        print_status "Dependencies installed successfully"
    else
        print_error "requirements.txt not found"
        exit 1
    fi
}

# Create necessary directories
create_directories() {
    print_status "Creating necessary directories..."
    
    directories=(
        "media/scans/original"
        "media/scans/processed"
        "media/models"
        "media/datasets"
        "media/training/checkpoints"
        "media/training/logs"
        "media/training/metrics"
        "media/training/weights"
        "media/reports"
        "static/css"
        "static/js"
        "static/images"
        "templates/accounts"
        "templates/scanner"
        "templates/training"
        "templates/dashboard"
        "logs"
    )
    
    for dir in "${directories[@]}"; do
        mkdir -p "$dir"
    done
    
    print_status "Directories created"
}

# Download YOLOv5 model
download_yolov5() {
    print_status "Setting up YOLOv5..."
    
    # Clone YOLOv5 repository if not exists
    if [ ! -d "yolov5" ]; then
        print_status "Cloning YOLOv5 repository..."
        git clone https://github.com/ultralytics/yolov5.git
    else
        print_warning "YOLOv5 directory already exists"
    fi
    
    # Install YOLOv5 requirements
    if [ -d "yolov5" ]; then
        print_status "Installing YOLOv5 requirements..."
        cd yolov5
        pip install -r requirements.txt
        cd ..
    fi
    
    # Create models directory and download pre-trained model
    mkdir -p models
    if [ ! -f "models/yolov5s.pt" ]; then
        print_status "Downloading pre-trained YOLOv5s model..."
        python3 -c "
import torch
torch.hub.load('ultralytics/yolov5', 'yolov5s', pretrained=True)
print('YOLOv5s model downloaded successfully')
"
    fi
}

# Setup Redis (optional)
setup_redis() {
    print_status "Setting up Redis..."
    
    # Check if Redis is installed
    if command -v redis-server &> /dev/null; then
        print_status "Redis is already installed"
    else
        print_warning "Redis is not installed. Installing Redis..."
        
        # Install Redis based on OS
        if [[ "$OSTYPE" == "linux-gnu"* ]]; then
            # Linux
            if command -v apt-get &> /dev/null; then
                sudo apt-get update
                sudo apt-get install -y redis-server
            elif command -v yum &> /dev/null; then
                sudo yum install -y redis
            else
                print_error "Unable to install Redis automatically. Please install Redis manually."
            fi
        elif [[ "$OSTYPE" == "darwin"* ]]; then
            # macOS
            if command -v brew &> /dev/null; then
                brew install redis
            else
                print_error "Homebrew not found. Please install Redis manually."
            fi
        else
            print_error "Unsupported operating system. Please install Redis manually."
        fi
    fi
    
    # Start Redis
    if command -v redis-server &> /dev/null; then
        print_status "Starting Redis server..."
        redis-server --daemonize yes --port 6379
        print_status "Redis server started on port 6379"
    fi
}

# Setup database
setup_database() {
    print_status "Setting up database..."
    
    # Make migrations
    python manage.py makemigrations
    
    # Apply migrations
    python manage.py migrate
    
    print_status "Database setup completed"
}

# Create superuser
create_superuser() {
    print_status "Creating superuser..."
    
    # Check if superuser already exists
    if python manage.py shell -c "from django.contrib.auth import get_user_model; User = get_user_model(); print(User.objects.filter(is_superuser=True).count())" | grep -q "1"; then
        print_warning "Superuser already exists"
    else
        print_status "Creating new superuser..."
        echo "from django.contrib.auth import get_user_model; User = get_user_model(); User.objects.create_superuser('admin', 'admin@clearscan.com', 'admin123', user_type='admin', first_name='Admin', last_name='User')" | python manage.py shell
        print_status "Superuser created with username: admin, password: admin123"
    fi
}

# Generate dummy data
generate_dummy_data() {
    print_status "Generating dummy data..."
    
    if [ -f "scripts/create_dummy_data.py" ]; then
        python scripts/create_dummy_data.py
        print_status "Dummy data generated successfully"
    else
        print_warning "Dummy data script not found. Skipping dummy data generation."
    fi
}

# Collect static files
collect_static() {
    print_status "Collecting static files..."
    python manage.py collectstatic --noinput
}

# Run tests
run_tests() {
    print_status "Running tests..."
    
    # Create a simple test to check if the setup is working
    python manage.py check
    if [ $? -eq 0 ]; then
        print_status "System check passed"
    else
        print_error "System check failed"
        exit 1
    fi
}

# Main setup function
main() {
    print_status "Starting ClearScan AI setup..."
    
    # Check Python
    check_python
    
    # Create virtual environment
    create_venv
    
    # Activate virtual environment
    activate_venv
    
    # Upgrade pip
    upgrade_pip
    
    # Install dependencies
    install_dependencies
    
    # Create directories
    create_directories
    
    # Setup YOLOv5
    download_yolov5
    
    # Setup Redis
    setup_redis
    
    # Setup database
    setup_database
    
    # Create superuser
    create_superuser
    
    # Collect static files
    collect_static
    
    # Run tests
    run_tests
    
    # Generate dummy data
    generate_dummy_data
    
    print_status "Setup completed successfully!"
    print_status "========================================"
    print_status "ClearScan AI is ready to use!"
    print_status "========================================"
    print_status ""
    print_status "To start the development server:"
    print_status "1. Activate virtual environment: source venv/bin/activate"
    print_status "2. Start Celery worker (optional): celery -A clearscan worker --loglevel=info"
    print_status "3. Start Redis server (if not running): redis-server"
    print_status "4. Start Django server: python manage.py runserver"
    print_status ""
    print_status "Login credentials:"
    print_status "Admin: admin / admin123"
    print_status "Trainer: trainer1 / password123"
    print_status "Radiologist: radiologist1 / password123"
    print_status "Surgeon: surgeon1 / password123"
    print_status "Viewer: viewer1 / password123"
    print_status ""
    print_status "Access the application at: http://127.0.0.1:8000"
}

# Run main function
main "$@"
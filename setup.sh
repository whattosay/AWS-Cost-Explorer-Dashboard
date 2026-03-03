#!/bin/bash
# Development Environment Setup Script

set -e

echo "🚀 Setting up AWS Cost Explorer Dashboard development environment..."

# Check Python version
python_version=$(python3 --version 2>&1 | cut -d' ' -f2)
echo "✓ Python version: $python_version"

# Check if we have Python 3.8+
if ! python3 -c "import sys; assert sys.version_info >= (3, 8)"; then
    echo "❌ Python 3.8+ is required"
    exit 1
fi

# Create virtual environment
echo "📦 Creating virtual environment..."
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate

# Upgrade pip
echo "⬆️  Upgrading pip..."
pip install --upgrade pip

# Install requirements
echo "📚 Installing Python dependencies..."
pip install -r requirements.txt

# Install development dependencies
echo "🔧 Installing development dependencies..."
pip install pytest pytest-cov black flake8 mypy bandit

# Create necessary directories
echo "📁 Creating directories..."
mkdir -p logs data tests

# Set environment variables
echo "🔧 Setting up environment..."
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cat > .env << EOF
# Development environment variables
FLASK_ENV=development
DASHBOARD_HOST=0.0.0.0
DASHBOARD_PORT=8081
LOG_LEVEL=DEBUG
REDIS_URL=redis://localhost:6379/1
AWS_DEFAULT_REGION=us-east-1

# For local testing without AWS credentials
# AWS_LOCAL_TESTING=true
EOF
    echo "✓ .env file created. Please update with your settings."
else
    echo "✓ .env file already exists"
fi

# Create local config
if [ ! -f "config/local_config.yaml" ]; then
    echo "Creating local configuration..."
    cp config/app_config.yaml config/local_config.yaml
    echo "✓ Local config created"
fi

echo ""
echo "🎉 Setup complete!"
echo ""
echo "Next steps:"
echo "1. Activate virtual environment: source venv/bin/activate"
echo "2. Update config/aws_accounts.yaml with your AWS accounts"
echo "3. Configure AWS credentials (aws configure or IAM role)"
echo "4. Start Redis (optional): redis-server"
echo "5. Run the dashboard: python src/dashboard_app.py"
echo ""
echo "For Docker deployment:"
echo "1. Build: docker-compose build"
echo "2. Run: docker-compose up -d"
echo ""
echo "For more information, see README.md"
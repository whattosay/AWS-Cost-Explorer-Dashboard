#!/bin/bash
# Quick Test Setup Script for AWS Cost Dashboard

set -e

echo "🧪 AWS Cost Explorer Dashboard - Test Setup"
echo "=========================================="

# Check if Docker is running
if ! docker info >/dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

echo "✅ Docker is running"

# Check if required files exist
if [ ! -f ".env.test.example" ]; then
    echo "❌ .env.test.example not found. Make sure you're in the project root directory."
    exit 1
fi

# Create .env.test if it doesn't exist
if [ ! -f ".env.test" ]; then
    echo "📝 Creating .env.test from template..."
    cp .env.test.example .env.test
    echo "✅ .env.test created"
else
    echo "✅ .env.test already exists"
fi

# Create test config if it doesn't exist in the configured state
if [ ! -f "config/test_aws_accounts.yaml" ] || grep -q "YOUR_PERSONAL_ACCOUNT_ID" config/test_aws_accounts.yaml; then
    echo ""
    echo "🔧 AWS Account Configuration Required"
    echo "======================================"
    
    read -p "Enter your AWS Account ID (12 digits): " account_id
    read -p "Enter a name for your account (e.g., my-personal-account): " account_name
    
    # Validate account ID (12 digits)
    if [[ ! $account_id =~ ^[0-9]{12}$ ]]; then
        echo "❌ Invalid account ID. Must be exactly 12 digits."
        exit 1
    fi
    
    # Create the test config
    cat > config/test_aws_accounts.yaml << EOF
# TEST CONFIGURATION - Personal AWS Account
accounts:
  - id: "$account_id"
    name: "$account_name"
    role_name: ""
    region: "us-east-1"
    enabled: true
    use_direct_credentials: true
EOF
    echo "✅ Test AWS account configuration created"
fi

echo ""
echo "🔐 AWS Credentials Configuration Required"
echo "========================================"
echo "Please edit .env.test and add your AWS credentials:"
echo ""
echo "AWS_ACCESS_KEY_ID=your-access-key-here"
echo "AWS_SECRET_ACCESS_KEY=your-secret-key-here"
echo ""

# Ask if user wants to open the file for editing
if command -v code >/dev/null 2>&1; then
    read -p "Open .env.test in VS Code for editing? (y/n): " open_vscode
    if [[ $open_vscode =~ ^[Yy]$ ]]; then
        code .env.test
        echo "Please update your AWS credentials in VS Code, then return here."
        read -p "Press Enter after updating your credentials..."
    fi
elif command -v nano >/dev/null 2>&1; then
    read -p "Open .env.test in nano for editing? (y/n): " open_nano
    if [[ $open_nano =~ ^[Yy]$ ]]; then
        nano .env.test
    fi
else
    echo "Please edit .env.test with your preferred editor and add your AWS credentials."
    read -p "Press Enter after updating your credentials..."
fi

# Verify credentials are set
if grep -q "YOUR_ACCESS_KEY_HERE" .env.test || grep -q "YOUR_SECRET_KEY_HERE" .env.test; then
    echo ""
    echo "⚠️  WARNING: .env.test still contains placeholder values."
    echo "Please update AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY with your actual credentials."
    read -p "Continue anyway? (y/n): " continue_setup
    if [[ ! $continue_setup =~ ^[Yy]$ ]]; then
        echo "Setup cancelled. Please update .env.test and run this script again."
        exit 1
    fi
fi

echo ""
echo "🚀 Starting Test Environment"
echo "============================"

# Build and start the containers
echo "Building Docker image..."
docker-compose -f docker-compose.test.yml build

echo "Starting services..."
docker-compose -f docker-compose.test.yml up -d

echo "Waiting for services to start..."
sleep 10

# Check if services are running
if docker-compose -f docker-compose.test.yml ps | grep -q "Up"; then
    echo "✅ Services are starting up"
    
    # Wait for health check
    echo "Waiting for dashboard to be ready..."
    for i in {1..30}; do
        if curl -f http://localhost:8080/api/health >/dev/null 2>&1; then
            echo "✅ Dashboard is ready!"
            break
        fi
        echo "Waiting... ($i/30)"
        sleep 2
    done
    
    echo ""
    echo "🎉 Test Environment Ready!"
    echo "========================="
    echo ""
    echo "Dashboard URL: http://localhost:8080"
    echo "Health Check:  http://localhost:8080/api/health"
    echo "API Data:      http://localhost:8080/api/data"
    echo ""
    echo "Commands:"
    echo "  View logs:   docker-compose -f docker-compose.test.yml logs -f dashboard"
    echo "  Stop test:   docker-compose -f docker-compose.test.yml down"
    echo ""
    
    # Offer to open browser
    if command -v open >/dev/null 2>&1; then  # macOS
        read -p "Open dashboard in browser? (y/n): " open_browser
        if [[ $open_browser =~ ^[Yy]$ ]]; then
            open http://localhost:8080
        fi
    elif command -v xdg-open >/dev/null 2>&1; then  # Linux
        read -p "Open dashboard in browser? (y/n): " open_browser
        if [[ $open_browser =~ ^[Yy]$ ]]; then
            xdg-open http://localhost:8080
        fi
    fi
    
else
    echo "❌ Failed to start services. Check the logs:"
    docker-compose -f docker-compose.test.yml logs
    exit 1
fi

echo ""
echo "🔍 Troubleshooting:"
echo "If you don't see cost data, make sure:"
echo "1. Cost Explorer is enabled in your AWS account (Billing Console)"
echo "2. Your credentials have ce:GetCostAndUsage permission"
echo "3. Your account has some historical usage (may take 24 hours for new accounts)"
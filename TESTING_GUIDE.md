# Quick Testing Setup Guide

This guide will help you quickly test the AWS Cost Explorer Dashboard with your personal AWS account using Docker.

## Prerequisites

- Docker and Docker Compose installed
- Your AWS Access Key ID and Secret Access Key
- Your AWS Account ID (12-digit number)

## Quick Start (5 minutes)

### 1. Setup Test Configuration

**Create your AWS credentials file:**
```bash
cp .env.test.example .env.test
```

**Edit `.env.test` with your credentials:**
```bash
# Replace with your actual credentials
AWS_ACCESS_KEY_ID=AKIA...YOUR_ACCESS_KEY
AWS_SECRET_ACCESS_KEY=your-secret-access-key-here
```

### 2. Configure Your AWS Account

**Edit `config/test_aws_accounts.yaml`:**
```yaml
accounts:
  - id: "123456789012"  # Replace with YOUR account ID
    name: "my-personal-account"
    role_name: ""
    region: "us-east-1"
    enabled: true
    use_direct_credentials: true
```

### 3. Start the Dashboard

```bash
# Start the test environment
docker-compose -f docker-compose.test.yml up -d

# Check if services are running
docker-compose -f docker-compose.test.yml ps

# Follow the logs
docker-compose -f docker-compose.test.yml logs -f dashboard
```

### 4. Access Your Dashboard

Open your browser and go to: **http://localhost:8080**

- **Health Check**: http://localhost:8080/api/health
- **Raw Data**: http://localhost:8080/api/data

## What You Should See

If everything is working correctly:

1. **Dashboard Home**: Interactive cost overview with charts
2. **Account Summary**: Your account name and current costs
3. **Service Breakdown**: Pie chart showing AWS services you're using
4. **Cost Trends**: Historical cost data (if you have past usage)

## Troubleshooting

### Dashboard Won't Start
```bash
# Check container logs
docker-compose -f docker-compose.test.yml logs dashboard

# Common issues:
# - Invalid AWS credentials
# - Missing account ID in config
# - Port 8080 already in use
```

### No Cost Data Showing
```bash
# Check if Cost Explorer is enabled in your AWS account
# Go to AWS Console > Billing & Cost Management > Cost Explorer
# It may take 24 hours to show data for new accounts

# Test your AWS credentials
docker exec aws-cost-dashboard-test aws sts get-caller-identity
```

### API Errors
```bash
# Check AWS permissions - ensure your user/role has Cost Explorer permissions:
# - ce:GetCostAndUsage
# - ce:GetUsageReport
```

## Testing Different Scenarios

### Test with Minimal AWS Usage
If your account has minimal usage, you might see:
- Very low costs (under $1)
- Limited service data
- Short historical trends

### Test Data Refresh
```bash
# Force refresh the data
curl -X POST http://localhost:8080/api/refresh
```

### Test API Endpoints
```bash
# Get account data
curl http://localhost:8080/api/accounts

# Get health status
curl http://localhost:8080/api/health

# Get service breakdown
curl http://localhost:8080/api/services
```

## Stop the Test Environment

```bash
# Stop and remove containers
docker-compose -f docker-compose.test.yml down

# Remove volumes (optional)
docker-compose -f docker-compose.test.yml down -v
```

## Security Reminder

🔒 **Important**: Your `.env.test` file contains sensitive credentials:
- Never commit this file to version control
- Keep it secure on your local machine
- Delete it when testing is complete

## Next Steps

If testing is successful:
1. The dashboard is ready for production deployment
2. Configure production AWS IAM roles (no hardcoded credentials)
3. Set up proper environment configurations
4. Deploy using the production docker-compose or Jenkins pipeline

## Getting Help

If you encounter issues:
1. Check the logs: `docker-compose -f docker-compose.test.yml logs dashboard`
2. Verify AWS credentials work: `aws sts get-caller-identity`
3. Ensure Cost Explorer is enabled in your AWS account
4. Check that your AWS user has the required permissions

## Expected Test Results

With a typical personal AWS account, you should see:
- **Total Monthly Cost**: $0.01 - $50+ (depending on usage)
- **Top Services**: EC2, S3, Lambda, etc. (whatever you're using)
- **Historical Data**: Last 3-6 months (if available)
- **Real-time Updates**: Data refreshes every 2 minutes in test mode

Your dashboard is working correctly if you can see cost data, even if the amounts are small!
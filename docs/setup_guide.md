# Setup Guide - AWS Cost Explorer Dashboard

This guide will help you set up the AWS Cost Explorer Dashboard from scratch.

## Overview

The AWS Cost Explorer Dashboard is a real-time web application that provides comprehensive cost monitoring across multiple AWS accounts. It replaces the traditional email report system with an interactive dashboard accessible 24/7.

## Prerequisites

Before starting, ensure you have:

### System Requirements
- **Python 3.8+**
- **Docker & Docker Compose**
- **Git**
- **AWS CLI** (configured)
- **Redis** (optional, for caching)

### AWS Requirements
- **AWS accounts** to monitor
- **IAM roles** with Cost Explorer permissions
- **Cross-account role assumption** capability

### Jenkins Requirements (for CI/CD)
- **Jenkins 2.400+**
- **Required plugins** (see Jenkins setup guide)
- **Docker support** on build agents

## Installation Methods

Choose your preferred installation method:

### Method 1: Local Development Setup

1. **Clone the Repository**
   ```bash
   git clone <your-repository-url>
   cd AWSCostExplorerDashboard
   ```

2. **Run Setup Script**
   ```bash
   chmod +x setup.sh
   ./setup.sh
   ```
   This will:
   - Create Python virtual environment
   - Install all dependencies
   - Create configuration files
   - Set up directory structure

3. **Configure AWS Accounts**
   Edit `config/aws_accounts.yaml`:
   ```yaml
   accounts:
     - id: "123456789012"
       name: "Production Account"
       role_name: "CostExplorerRole"
       region: "us-east-1"
       enabled: true
   ```

4. **Set Environment Variables**
   Create/edit `.env` file:
   ```bash
   FLASK_ENV=development
   DASHBOARD_PORT=8081
   LOG_LEVEL=DEBUG
   REDIS_URL=redis://localhost:6379/1
   AWS_DEFAULT_REGION=us-east-1
   ```

5. **Start the Application**
   ```bash
   source venv/bin/activate
   python src/dashboard_app.py
   ```

6. **Access Dashboard**
   Open http://localhost:8081

### Method 2: Docker Development Setup

1. **Clone and Build**
   ```bash
   git clone <your-repository-url>
   cd AWSCostExplorerDashboard
   ```

2. **Configure Environment**
   Update `config/aws_accounts.yaml` with your accounts

3. **Start with Docker Compose**
   ```bash
   cd docker
   docker-compose up -d
   ```

4. **Access Dashboard**
   Open http://localhost:8080

### Method 3: Production Deployment

1. **Build Production Image**
   ```bash
   docker build -f docker/Dockerfile -t aws-cost-dashboard .
   ```

2. **Deploy with Docker Compose (Production)**
   ```bash
   cd docker
   docker-compose --profile production up -d
   ```
   This starts:
   - Dashboard application
   - Redis cache
   - Nginx reverse proxy (with SSL support)

## Configuration

### AWS Account Configuration

The `config/aws_accounts.yaml` file defines which AWS accounts to monitor:

```yaml
accounts:
  - id: "123456789012"
    name: "production-account"
    role_name: "CostExplorerRole"
    region: "us-east-1" 
    enabled: true
    
  - id: "123456789013"
    name: "development-account"
    role_name: "CostExplorerRole"
    region: "us-east-1"
    enabled: true
```

**Configuration Options:**
- `id`: 12-digit AWS account ID
- `name`: Human-readable account name
- `role_name`: IAM role to assume for cost data (default: "CostExplorerRole")
- `region`: AWS region for API calls (default: "us-east-1")
- `enabled`: Enable/disable monitoring for this account

### IAM Role Setup

Each monitored account needs a role with these permissions:

**Cost Explorer Policy:**
```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "ce:GetCostAndUsage",
                "ce:GetUsageReport", 
                "ce:DescribeCostCategoryDefinition",
                "ce:GetRightsizingRecommendation"
            ],
            "Resource": "*"
        }
    ]
}
```

**Trust Relationship (for cross-account access):**
```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {
                "AWS": "arn:aws:iam::JENKINS-ACCOUNT-ID:role/JenkinsRole"
            },
            "Action": "sts:AssumeRole"
        }
    ]
}
```

### Application Configuration

Edit `config/app_config.yaml` for application settings:

```yaml
dashboard:
  host: "0.0.0.0"
  port: 8080
  auto_refresh_interval: 300  # 5 minutes

cache:
  enabled: true
  redis_url: "redis://localhost:6379/0"
  default_ttl: 300

aws:
  default_region: "us-east-1"
  
logging:
  level: "INFO"
```

## Environment Variables

Key environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `DASHBOARD_HOST` | Host to bind to | `0.0.0.0` |
| `DASHBOARD_PORT` | Port to listen on | `8080` |
| `FLASK_ENV` | Flask environment | `production` |
| `LOG_LEVEL` | Logging level | `INFO` |
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379/0` |
| `AWS_DEFAULT_REGION` | AWS region | `us-east-1` |

## Testing the Setup

### 1. Run Tests
```bash
source venv/bin/activate
pytest tests/ -v
```

### 2. Health Check
Visit http://localhost:8080/api/health

Expected response:
```json
{
    "status": "healthy",
    "timestamp": "2024-03-03T10:30:00",
    "version": "1.0.0"
}
```

### 3. Data Validation
Visit http://localhost:8080/api/data to see cost data

### 4. Dashboard Access
Open http://localhost:8080 for the full dashboard

## Troubleshooting

### Common Issues

**1. AWS Authentication Errors**
```
Error: Unable to locate credentials
```
Solutions:
- Configure AWS credentials: `aws configure`
- Use IAM roles on EC2/ECS
- Check IAM permissions

**2. Redis Connection Failed**
```
Warning: Redis not available, continuing without cache
```
Solutions:
- Install Redis: `brew install redis` (macOS) or `apt install redis` (Ubuntu)
- Start Redis: `redis-server`
- Update REDIS_URL in environment

**3. No Cost Data**
```
No account data available
```
Solutions:
- Verify AWS account IDs in config
- Check IAM role permissions
- Ensure Cost Explorer is enabled in AWS accounts
- Verify cross-account role trust relationships

**4. Port Already in Use**
```
Error: [Errno 48] Address already in use
```
Solutions:
- Change port: `export DASHBOARD_PORT=8081`
- Find and kill process: `lsof -ti:8080 | xargs kill`

### Logging

Application logs include:
- AWS API calls and responses
- Authentication attempts
- Data processing status
- Error details

**View logs:**
```bash
# Docker deployment
docker-compose logs -f dashboard

# Local development
tail -f logs/app.log
```

### Performance Tips

1. **Enable Redis** for better performance with multiple accounts
2. **Adjust cache TTL** based on your needs (5-15 minutes recommended)
3. **Use concurrent fetching** for faster data loading
4. **Monitor AWS API limits** to avoid throttling

## Security Considerations

1. **Network Security**
   - Use HTTPS in production
   - Restrict access with firewall rules
   - Consider VPN for internal access

2. **AWS Security**
   - Use least-privilege IAM roles
   - Enable CloudTrail for audit logs
   - Rotate credentials regularly

3. **Application Security**
   - Keep dependencies updated
   - Run security scans (included in Jenkins pipeline)
   - Use non-root containers

## Scaling Considerations

For large organizations:

1. **Database Storage**: Consider adding PostgreSQL for historical data
2. **Load Balancing**: Use multiple dashboard instances behind load balancer
3. **Caching Strategy**: Use Redis Cluster for high availability
4. **Monitoring**: Add Prometheus/Grafana for application monitoring

## Migration from Email Reports

If replacing an existing email report system:

1. **Data Compatibility**: The dashboard uses the same AWS Cost Explorer APIs
2. **Schedule Migration**: Replace cron jobs with dashboard access
3. **User Training**: Provide dashboard access training
4. **Parallel Running**: Run both systems during transition period

## Next Steps

After successful setup:
1. Set up Jenkins CI/CD pipeline (see `jenkins/setup-guide.md`)
2. Configure production deployment
3. Set up monitoring and alerting
4. Train team members on dashboard usage
5. Plan for cost optimization based on insights

## Support

For additional help:
1. Check the troubleshooting section above
2. Review application logs
3. Verify AWS permissions and connectivity
4. Contact your DevOps team for infrastructure issues

## Additional Resources

- [Deployment Guide](deployment.md)
- [Jenkins Integration Guide](../jenkins/setup-guide.md)
- [API Documentation](api_documentation.md)
- [User Guide](user_guide.md)
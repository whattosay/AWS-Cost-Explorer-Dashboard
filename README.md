# AWS Cost Explorer Dashboard

A comprehensive real-time AWS cost monitoring dashboard that provides cost analysis across multiple AWS accounts with interactive visualizations and automated reporting.

## 🚀 Features

- **Real-time Cost Monitoring**: Live cost data across multiple AWS accounts
- **Interactive Dashboard**: Web-based dashboard with filtering, sorting, and visualization
- **Multi-Account Support**: Monitor costs across multiple AWS accounts using IAM roles
- **Jenkins Integration**: CI/CD pipeline for automated builds and deployments
- **Docker Support**: Containerized deployment for easy setup
- **Cost Analytics**: Trend analysis, service breakdown, and cost alerts
- **Responsive Design**: Mobile-friendly interface

## 📋 Prerequisites

- Python 3.8+
- AWS CLI configured with appropriate IAM roles
- Redis (for caching, optional but recommended)
- Docker (for containerized deployment)
- Jenkins (for CI/CD pipeline)

## 🏗️ Architecture

```
├── src/                    # Core application code
│   ├── aws_cost_analyzer.py    # Modified cost analyzer with dashboard integration
│   ├── dashboard_app.py        # Flask/Dash web application
│   ├── data_service.py         # Data fetching and caching service
│   └── utils/                  # Utility functions
├── dashboard/              # Dashboard frontend components
│   ├── components/             # Reusable dashboard components
│   ├── static/                 # CSS, JS, images
│   └── templates/              # HTML templates
├── config/                 # Configuration files
│   ├── aws_accounts.yaml      # AWS account configurations
│   ├── app_config.yaml        # Application settings
│   └── logging_config.yaml    # Logging configuration
├── jenkins/                # Jenkins pipeline files
│   └── Jenkinsfile            # CI/CD pipeline definition
├── docker/                 # Docker configuration
│   ├── Dockerfile             # Application container
│   └── docker-compose.yml     # Multi-service setup
└── docs/                   # Documentation
    ├── setup_guide.md         # Setup and installation guide
    ├── deployment.md          # Deployment instructions
    └── api_documentation.md   # API documentation
```

## 🚀 Quick Start

### 1. Clone and Setup

```bash
git clone <repository-url>
cd AWSCostExplorerDashboard
pip install -r requirements.txt
```

### 2. Configure AWS Accounts

Edit `config/aws_accounts.yaml` to include your AWS accounts:

```yaml
accounts:
  - id: "123456789012"
    name: "Production Account"
    role_name: "CostExplorerRole"
  - id: "123456789013"
    name: "Development Account"
    role_name: "CostExplorerRole"
```

### 3. Environment Variables

```bash
export REDIS_URL=redis://localhost:6379/0  # Optional
export LOG_LEVEL=INFO
export FLASK_ENV=production
```

### 4. Run the Dashboard

```bash
python src/dashboard_app.py
```

Visit `http://localhost:8080` to access the dashboard.

## 🐳 Docker Deployment

### Build and Run with Docker

```bash
# Build the image
docker build -f docker/Dockerfile -t aws-cost-dashboard .

# Run with docker-compose
cd docker
docker-compose up -d
```

## 🔧 Jenkins Integration

The project includes a complete Jenkins pipeline configuration:

1. **Build Stage**: Install dependencies and run tests
2. **Test Stage**: Run unit tests and linting
3. **Build Docker Image**: Create containerized application
4. **Deploy Stage**: Deploy to target environment

### Setup Jenkins Pipeline

1. Create a new Pipeline job in Jenkins
2. Point to the `jenkins/Jenkinsfile` in your repository
3. Configure necessary credentials:
   - AWS IAM roles for cost access
   - Docker registry credentials
   - Deployment environment credentials

## 📊 Dashboard Features

### Cost Overview
- Total monthly and weekly costs
- Cost trends and percentage changes
- Account-wise cost breakdown

### Interactive Visualizations
- Service cost distribution (pie/bar charts)
- Monthly cost trends (line charts) 
- Account comparison charts
- Cost change heat maps

### Filtering and Analysis
- Filter by date range, account, and service
- Sort by various cost metrics
- Export data in multiple formats
- Real-time data updates

### Alerting (Future Enhancement)
- Cost threshold alerts
- Unusual spending pattern detection
- Email/Slack notifications

## 🔧 Configuration

### AWS IAM Role Requirements

The IAM role used for cost data access should have the following policy:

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

### Application Configuration

Key configuration files:
- `config/aws_accounts.yaml`: AWS account definitions
- `config/app_config.yaml`: Application settings
- `config/logging_config.yaml`: Logging configuration

## 🚀 Deployment Options

### 1. Local Development
```bash
python src/dashboard_app.py
```

### 2. Docker Container
```bash
docker-compose up -d
```

### 3. Kubernetes (Advanced)
Kubernetes manifests available in the `k8s/` directory (to be created).

### 4. AWS ECS/Fargate
CloudFormation/Terraform templates available in the `infrastructure/` directory (to be created).

## 📈 Monitoring and Logging

- Application logs are structured and configurable
- Health check endpoints available
- Performance metrics collection ready
- Error tracking and alerting capabilities

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests for new functionality
5. Submit a pull request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For setup assistance or questions:
1. Check the documentation in the `docs/` directory
2. Review the configuration examples
3. Check the troubleshooting section in `docs/setup_guide.md`

## 🔄 Migration from Report-based System

If you're migrating from the existing email report system:
1. The core AWS cost fetching logic remains the same
2. Replace email generation with dashboard data endpoints
3. Update Jenkins pipeline to deploy dashboard instead of running reports
4. Configure real-time data refresh instead of scheduled reports

## 🚧 Roadmap

- [ ] Real-time cost alerting system
- [ ] Advanced cost optimization recommendations  
- [ ] Integration with AWS Budgets API
- [ ] Multi-cloud support (Azure, GCP)
- [ ] Advanced analytics and ML-based insights
- [ ] Mobile app for cost monitoring
# AWS Cost Explorer Dashboard - Copilot Instructions

This project is an AWS Cost Explorer Dashboard that provides real-time cost analysis across multiple AWS accounts.

## Project Structure
- `/src/` - Main application source code
- `/dashboard/` - Dashboard components and web interface  
- `/jenkins/` - Jenkins pipeline configurations
- `/config/` - Configuration files for AWS accounts and settings
- `/docker/` - Docker configuration files
- `/docs/` - Documentation and setup guides

## Key Features
- Real-time AWS cost monitoring across multiple accounts
- Interactive web dashboard with filtering and visualization
- Jenkins integration for CI/CD
- Docker containerization for easy deployment
- IAM role-based AWS account access
- Cost trend analysis and alerting

## Development Guidelines
- Follow Python best practices and PEP 8 styling
- Use environment variables for sensitive configuration
- Implement proper error handling and logging
- Create modular, testable code
- Document all configuration options

## AWS Integration
- Uses IAM roles for cross-account access
- Integrates with AWS Cost Explorer API
- Supports multiple AWS account monitoring
- Implements proper credential management
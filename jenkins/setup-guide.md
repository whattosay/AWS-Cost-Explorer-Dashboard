# Jenkins Integration Guide for AWS Cost Explorer Dashboard

This guide helps you set up the AWS Cost Explorer Dashboard in your Jenkins environment.

## Prerequisites

### 1. Jenkins Plugins Required
Install the following plugins in your Jenkins instance:
- **Pipeline**: For pipeline support
- **Docker Pipeline**: For Docker build/push
- **AWS Credentials**: For AWS authentication
- **Blue Ocean** (optional): For better pipeline visualization
- **Slack Notification** (optional): For Slack alerts
- **Email Extension**: For email notifications
- **HTML Publisher**: For test/coverage reports

### 2. System Requirements
- Jenkins 2.400+
- Docker installed on Jenkins agents
- Python 3.8+ on build agents
- AWS CLI configured
- Access to Docker registry (ECR recommended)

## Setup Instructions

### Step 1: Configure AWS Credentials

1. Navigate to **Manage Jenkins > Manage Credentials**
2. Add the following credentials:

**AWS Account ID**
- **Kind**: Secret text
- **ID**: `aws-account-id`
- **Secret**: Your AWS account ID (12 digits)

**AWS IAM Role Credentials** (if using IAM roles)
- **Kind**: AWS Credentials
- **ID**: `aws-cost-dashboard-role`
- **Access Key ID**: (if not using IAM roles on EC2)
- **Secret Access Key**: (if not using IAM roles on EC2)

**ECR/Docker Registry Credentials**
- **Kind**: AWS Credentials
- **ID**: `ecr-credentials`
- **Access Key ID**: ECR access key
- **Secret Access Key**: ECR secret key

### Step 2: Configure Application-Specific Credentials

**Redis URL**
- **Kind**: Secret text
- **ID**: `redis-url`
- **Secret**: `redis://your-redis-host:6379/0`

### Step 3: Create Jenkins Pipeline Job

1. **Create New Pipeline Job**
   - Go to Jenkins dashboard
   - Click "New Item"
   - Enter project name: `aws-cost-dashboard`
   - Select "Pipeline"
   - Click OK

2. **Configure Pipeline**
   - **Definition**: Pipeline script from SCM
   - **SCM**: Git
   - **Repository URL**: Your repository URL
   - **Credentials**: Your Git credentials
   - **Branch Specifier**: `*/main` (or your default branch)
   - **Script Path**: `jenkins/Jenkinsfile`

3. **Configure Build Triggers**
   - ✅ GitHub hook trigger for GITScm polling
   - ✅ Poll SCM: `H/15 * * * *` (every 15 minutes)

### Step 4: Environment Configuration

Update the Jenkinsfile environment variables in `jenkins/Jenkinsfile`:

```groovy
environment {
    // Update these values for your environment
    DOCKER_REGISTRY = 'your-account-id.dkr.ecr.us-east-1.amazonaws.com'
    AWS_DEFAULT_REGION = 'us-east-1'
    
    // Slack configuration (optional)
    SLACK_CHANNEL = '#your-deployment-channel'
    
    // Email configuration
    NOTIFICATION_EMAIL = 'your-devops-team@company.com'
}
```

### Step 5: Set Up Deployment Targets

#### For AWS ECS Deployment

1. **Create ECS Cluster and Service**
```bash
# Create cluster
aws ecs create-cluster --cluster-name cost-dashboard-cluster

# Create task definition (see docker/ecs-task-definition.json)
aws ecs register-task-definition --cli-input-json file://docker/ecs-task-definition.json

# Create service
aws ecs create-service \
    --cluster cost-dashboard-cluster \
    --service-name cost-dashboard-service \
    --task-definition cost-dashboard:1 \
    --desired-count 2
```

2. **Update Jenkinsfile deployment commands**
```groovy
// Replace placeholder deployment commands
aws ecs update-service \
    --cluster your-cluster-name \
    --service cost-dashboard-service \
    --force-new-deployment \
    --region ${AWS_DEFAULT_REGION}
```

#### For Kubernetes Deployment

1. **Create namespace and resources**
```bash
kubectl create namespace cost-dashboard
kubectl apply -f k8s/ -n cost-dashboard
```

2. **Update Jenkinsfile for Kubernetes**
```groovy
kubectl set image deployment/cost-dashboard \
    cost-dashboard=${DOCKER_IMAGE} \
    -n cost-dashboard
kubectl rollout status deployment/cost-dashboard -n cost-dashboard
```

### Step 6: Configure Monitoring and Alerts

#### Slack Integration (Optional)
1. Install Slack Notification plugin
2. Configure Slack in **Manage Jenkins > Configure System**
3. Add Slack token as credentials
4. Update Jenkinsfile with your Slack channel

#### Email Notifications
1. Configure SMTP in **Manage Jenkins > Configure System**
2. Update email addresses in Jenkinsfile

### Step 7: Security and IAM Setup

#### Required IAM Permissions for Jenkins Role

Create an IAM policy for Jenkins with the following permissions:

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "ecr:GetAuthorizationToken",
                "ecr:BatchCheckLayerAvailability",
                "ecr:GetDownloadUrlForLayer",
                "ecr:BatchGetImage",
                "ecr:InitiateLayerUpload",
                "ecr:UploadLayerPart",
                "ecr:CompleteLayerUpload",
                "ecr:PutImage"
            ],
            "Resource": "*"
        },
        {
            "Effect": "Allow",
            "Action": [
                "ecs:UpdateService",
                "ecs:DescribeServices",
                "ecs:DescribeTasks",
                "ecs:ListTasks"
            ],
            "Resource": "*"
        },
        {
            "Effect": "Allow",
            "Action": [
                "sts:AssumeRole"
            ],
            "Resource": "arn:aws:iam::*:role/CostExplorerRole"
        }
    ]
}
```

#### Cost Explorer IAM Roles

Each monitored AWS account needs a role with cost permissions:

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

**Trust Relationship** for CostExplorerRole:
```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {
                "AWS": "arn:aws:iam::JENKINS-ACCOUNT-ID:role/JenkinsExecutionRole"
            },
            "Action": "sts:AssumeRole"
        }
    ]
}
```

## Testing the Setup

### 1. Run Test Build
1. Go to your Jenkins job
2. Click "Build Now"
3. Monitor the pipeline execution in Blue Ocean or console output

### 2. Verify Deployment
1. Check that Docker image is built and pushed
2. Verify deployment to target environment
3. Test dashboard accessibility
4. Check health endpoint: `http://your-dashboard/api/health`

### 3. Test Auto-triggering
1. Make a commit to the repository
2. Verify that Jenkins automatically triggers the build
3. Check that the pipeline completes successfully

## Troubleshooting

### Common Issues

**Build fails at "Setup Python Environment"**
- Ensure Python 3.8+ is available on build agents
- Check that pip and venv modules are installed

**Docker build fails**
- Verify Docker daemon is running on build agent
- Check Docker registry credentials
- Ensure sufficient disk space

**AWS authentication errors**
- Verify AWS credentials are correctly configured
- Check IAM permissions
- Ensure trust relationships are set up correctly

**Deployment failures**
- Check ECS/Kubernetes cluster status
- Verify deployment commands in Jenkinsfile
- Check network connectivity to deployment targets

### Logs and Debugging

1. **Pipeline Console Output**: Check Jenkins job console output
2. **Application Logs**: Check deployed application logs
3. **AWS CloudWatch**: Monitor AWS service logs
4. **Docker Logs**: `docker logs <container-id>`

## Customization

### Branch Strategy
The default pipeline supports:
- **main**: Deploy to production (with approval)
- **develop**: Auto-deploy to development
- **feature branches**: Build and test only

### Environment-Specific Configurations
1. Copy `config/app_config.yaml` for each environment
2. Update environment variables in Jenkinsfile
3. Create separate deployment targets

### Adding New Accounts
1. Update `config/aws_accounts.yaml`
2. Ensure IAM roles exist in new accounts
3. Test manually before committing

## Support

For issues with this setup:
1. Check Jenkins logs and console output
2. Verify AWS permissions and connectivity
3. Test individual components (Docker build, AWS API calls)
4. Contact your DevOps team for infrastructure issues

## Next Steps

After successful setup:
1. Set up monitoring and alerting
2. Configure backup strategies
3. Implement additional security measures
4. Consider implementing blue-green deployments
5. Add integration tests for cost data accuracy
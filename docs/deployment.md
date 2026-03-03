# Deployment Guide - AWS Cost Explorer Dashboard

This guide covers various deployment strategies for the AWS Cost Explorer Dashboard in different environments.

## Deployment Overview

The dashboard can be deployed in several ways:
- **Local Development**: Direct Python execution
- **Docker Containers**: Single-host containerized deployment  
- **AWS ECS/Fargate**: Managed container service
- **Kubernetes**: Container orchestration
- **Jenkins CI/CD**: Automated deployments

## Prerequisites

### Infrastructure Requirements
- **Compute**: Minimum 1 CPU, 2GB RAM (recommended: 2 CPU, 4GB RAM)
- **Storage**: 10GB for application and logs
- **Network**: Outbound HTTPS access to AWS APIs
- **Dependencies**: Redis (optional but recommended)

### AWS Requirements
- Cross-account IAM roles configured
- Cost Explorer enabled in target accounts
- Appropriate network connectivity (VPC/security groups)

## Deployment Methods

### 1. Docker Compose Deployment (Recommended for Small Teams)

This is the simplest production-ready deployment method.

**Step 1: Prepare Environment**
```bash
git clone <repository>
cd AWSCostExplorerDashboard
```

**Step 2: Configure Application**
```bash
# Update AWS accounts
vim config/aws_accounts.yaml

# Set environment variables
cat > .env << EOF
FLASK_ENV=production
REDIS_URL=redis://redis:6379/0
AWS_DEFAULT_REGION=us-east-1
LOG_LEVEL=INFO
EOF
```

**Step 3: Deploy Stack**
```bash
cd docker
docker-compose --profile production up -d
```

This starts:
- Dashboard application (port 8080)
- Redis cache
- Nginx reverse proxy (ports 80/443)

**Step 4: Verify Deployment**
```bash
# Check services
docker-compose ps

# Check health
curl http://localhost/api/health

# View logs
docker-compose logs -f dashboard
```

### 2. AWS ECS/Fargate Deployment

For scalable, managed deployments in AWS.

**Step 1: Create Task Definition**

Create `ecs-task-definition.json`:
```json
{
    "family": "aws-cost-dashboard",
    "networkMode": "awsvpc",
    "requiresCompatibilities": ["FARGATE"],
    "cpu": "1024",
    "memory": "2048",
    "executionRoleArn": "arn:aws:iam::ACCOUNT:role/ecsTaskExecutionRole",
    "taskRoleArn": "arn:aws:iam::ACCOUNT:role/CostDashboardTaskRole",
    "containerDefinitions": [
        {
            "name": "dashboard",
            "image": "YOUR-ECR-URI/aws-cost-dashboard:latest",
            "portMappings": [
                {
                    "containerPort": 8080,
                    "protocol": "tcp"
                }
            ],
            "environment": [
                {"name": "FLASK_ENV", "value": "production"},
                {"name": "AWS_DEFAULT_REGION", "value": "us-east-1"},
                {"name": "REDIS_URL", "value": "redis://redis-cluster:6379/0"}
            ],
            "logConfiguration": {
                "logDriver": "awslogs",
                "options": {
                    "awslogs-group": "/ecs/aws-cost-dashboard",
                    "awslogs-region": "us-east-1",
                    "awslogs-stream-prefix": "ecs"
                }
            },
            "healthCheck": {
                "command": ["CMD-SHELL", "curl -f http://localhost:8080/api/health || exit 1"],
                "interval": 30,
                "timeout": 5,
                "retries": 3,
                "startPeriod": 60
            }
        }
    ]
}
```

**Step 2: Register Task Definition**
```bash
aws ecs register-task-definition \
    --cli-input-json file://ecs-task-definition.json
```

**Step 3: Create ECS Service**
```bash
aws ecs create-service \
    --cluster your-cluster \
    --service-name cost-dashboard \
    --task-definition aws-cost-dashboard:1 \
    --desired-count 2 \
    --launch-type FARGATE \
    --network-configuration "awsvpcConfiguration={subnets=[subnet-12345],securityGroups=[sg-12345],assignPublicIp=ENABLED}" \
    --load-balancers "targetGroupArn=arn:aws:elasticloadbalancing:region:account:targetgroup/cost-dashboard/12345,containerName=dashboard,containerPort=8080"
```

**Step 4: Create Application Load Balancer**
```bash
# Create ALB
aws elbv2 create-load-balancer \
    --name cost-dashboard-alb \
    --subnets subnet-12345 subnet-67890 \
    --security-groups sg-12345

# Create target group
aws elbv2 create-target-group \
    --name cost-dashboard-tg \
    --protocol HTTP \
    --port 8080 \
    --vpc-id vpc-12345 \
    --target-type ip \
    --health-check-path /api/health
```

### 3. Kubernetes Deployment

For container orchestration environments.

**Step 1: Create Namespace**
```yaml
# namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: cost-dashboard
```

**Step 2: Create ConfigMap**
```yaml
# configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: dashboard-config
  namespace: cost-dashboard
data:
  aws_accounts.yaml: |
    accounts:
      - id: "123456789012"
        name: "production-account"
        role_name: "CostExplorerRole"
        enabled: true
```

**Step 3: Create Deployment**
```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: cost-dashboard
  namespace: cost-dashboard
spec:
  replicas: 2
  selector:
    matchLabels:
      app: cost-dashboard
  template:
    metadata:
      labels:
        app: cost-dashboard
    spec:
      containers:
      - name: dashboard
        image: your-registry/aws-cost-dashboard:latest
        ports:
        - containerPort: 8080
        env:
        - name: FLASK_ENV
          value: "production"
        - name: REDIS_URL
          value: "redis://redis:6379/0"
        volumeMounts:
        - name: config
          mountPath: /app/config
        livenessProbe:
          httpGet:
            path: /api/health
            port: 8080
          initialDelaySeconds: 60
          periodSeconds: 30
        readinessProbe:
          httpGet:  
            path: /api/health
            port: 8080
          initialDelaySeconds: 30
          periodSeconds: 10
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
      volumes:
      - name: config
        configMap:
          name: dashboard-config
```

**Step 4: Create Service and Ingress**
```yaml
# service.yaml
apiVersion: v1
kind: Service
metadata:
  name: cost-dashboard-service
  namespace: cost-dashboard
spec:
  selector:
    app: cost-dashboard
  ports:
  - port: 80
    targetPort: 8080
  type: ClusterIP

---
# ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: cost-dashboard-ingress
  namespace: cost-dashboard
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: letsencrypt-prod
spec:
  tls:
  - hosts:
    - cost-dashboard.yourcompany.com
    secretName: cost-dashboard-tls
  rules:
  - host: cost-dashboard.yourcompany.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: cost-dashboard-service
            port:
              number: 80
```

**Deploy to Kubernetes:**
```bash
kubectl apply -f namespace.yaml
kubectl apply -f configmap.yaml
kubectl apply -f deployment.yaml
kubectl apply -f service.yaml
```

### 4. Jenkins CI/CD Deployment

Automated deployment using Jenkins (see `jenkins/setup-guide.md` for full details).

**Pipeline Stages:**
1. **Build**: Create Docker image
2. **Test**: Run automated tests
3. **Security Scan**: Vulnerability scanning
4. **Deploy Dev**: Automatic deployment to development
5. **Deploy Prod**: Manual approval for production

**Key Benefits:**
- Automated testing and quality checks
- Rollback capabilities
- Environment promotion workflow
- Integration with monitoring systems

## Environment-Specific Configurations

### Development Environment

```yaml
# config/environments/development.yaml
dashboard:
  debug: true
  port: 8081
cache:
  redis_url: "redis://localhost:6379/1"
logging:
  level: "DEBUG"
```

### Staging Environment

```yaml
# config/environments/staging.yaml
dashboard:
  debug: false
  host: "0.0.0.0"
cache:
  redis_url: "redis://staging-redis:6379/0"
logging:  
  level: "INFO"
```

### Production Environment

```yaml
# config/environments/production.yaml
dashboard:
  debug: false
  host: "0.0.0.0"
cache:
  redis_url: "${REDIS_URL}"
logging:
  level: "WARNING"
security:
  cors_enabled: false
  allowed_origins: ["https://yourdomain.com"]
```

## Post-Deployment Configuration

### 1. SSL/TLS Setup

**For Docker Compose with Nginx:**
```bash
# Generate SSL certificates
certbot certonly --standalone -d cost-dashboard.yourcompany.com

# Update nginx.conf with certificate paths
ssl_certificate /etc/letsencrypt/live/cost-dashboard.yourcompany.com/fullchain.pem;
ssl_certificate_key /etc/letsencrypt/live/cost-dashboard.yourcompany.com/privkey.pem;
```

**For AWS ALB:**
```bash
# Request certificate
aws acm request-certificate \
    --domain-name cost-dashboard.yourcompany.com \
    --validation-method DNS

# Attach to ALB listener
aws elbv2 create-listener \
    --load-balancer-arn arn:aws:elasticloadbalancing:region:account:loadbalancer/app/cost-dashboard-alb/1234567890 \
    --protocol HTTPS \
    --port 443 \
    --certificates CertificateArn=arn:aws:acm:region:account:certificate/12345 \
    --default-actions Type=forward,TargetGroupArn=arn:aws:elasticloadbalancing:region:account:targetgroup/cost-dashboard-tg/1234567890
```

### 2. Monitoring Setup

**CloudWatch (AWS):**
```bash
# Create log group
aws logs create-log-group --log-group-name /aws/ecs/cost-dashboard

# Create custom metrics
aws cloudwatch put-metric-data \
    --namespace "CostDashboard" \
    --metric-data MetricName=ActiveUsers,Value=1,Unit=Count
```

**Prometheus/Grafana (Kubernetes):**
```yaml
# ServiceMonitor for Prometheus
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: cost-dashboard-monitor
spec:
  selector:
    matchLabels:
      app: cost-dashboard
  endpoints:
  - port: http
    path: /metrics
```

### 3. Backup Strategy

**Configuration Backup:**
```bash
# Backup configuration
kubectl get configmap dashboard-config -o yaml > dashboard-config-backup.yaml

# Backup secrets
kubectl get secret dashboard-secrets -o yaml > dashboard-secrets-backup.yaml
```

**Data Backup:**
```bash
# Redis backup (if using persistent storage)
redis-cli --rdb /backup/dump.rdb

# Application logs
tar -czf logs-backup-$(date +%Y%m%d).tar.gz logs/
```

## Scaling Considerations

### Horizontal Scaling

**Docker Compose:**
```bash
docker-compose up -d --scale dashboard=3
```

**Kubernetes:**
```bash
kubectl scale deployment cost-dashboard --replicas=5
```

**ECS:**
```bash
aws ecs update-service \
    --cluster your-cluster \
    --service cost-dashboard \
    --desired-count 5
```

### Vertical Scaling

Update resource allocations:
- **Memory**: Increase for larger numbers of accounts
- **CPU**: Increase for faster data processing
- **Storage**: Monitor log growth and data caching

## Troubleshooting Deployment Issues

### Common Problems

**1. Container Won't Start**
```bash
# Check logs
docker logs container-id

# Common causes:
# - Missing configuration files
# - Invalid AWS credentials
# - Port conflicts
```

**2. Health Check Failures**
```bash
# Test health endpoint manually
curl -f http://container-ip:8080/api/health

# Check application logs for errors
kubectl logs deployment/cost-dashboard
```

**3. AWS API Access Issues**
```bash
# Test AWS credentials
aws sts get-caller-identity

# Test role assumption
aws sts assume-role --role-arn arn:aws:iam::123456789012:role/CostExplorerRole --role-session-name test
```

**4. Performance Issues**
```bash
# Monitor resource usage
docker stats
kubectl top pods

# Check Redis connections
redis-cli info clients
```

### Rollback Procedures

**Docker Compose:**
```bash
# Rollback to previous image
docker-compose down
docker-compose up -d --scale dashboard=0
# Update docker-compose.yml with previous image tag
docker-compose up -d
```

**Kubernetes:**
```bash
# Rollback deployment
kubectl rollout undo deployment/cost-dashboard

# Check rollout status
kubectl rollout status deployment/cost-dashboard
```

**ECS:**
```bash
# Update service to previous task definition
aws ecs update-service \
    --cluster your-cluster \
    --service cost-dashboard \
    --task-definition aws-cost-dashboard:PREVIOUS_REVISION
```

## Security Best Practices

1. **Network Security**
   - Use private subnets for application
   - Restrict security group rules
   - Enable VPC Flow Logs

2. **Container Security**
   - Use non-root users
   - Scan images for vulnerabilities
   - Keep base images updated

3. **AWS Security**
   - Use least-privilege IAM roles
   - Enable CloudTrail logging
   - Rotate access keys regularly

4. **Application Security**
   - Enable HTTPS only
   - Implement proper authentication
   - Monitor for suspicious activity

## Monitoring and Alerts

Set up monitoring for:
- Application health and uptime
- AWS API call success rates
- Cost data freshness
- Resource utilization
- Error rates and response times

## Performance Optimization

1. **Caching Strategy**
   - Use Redis for frequent data
   - Implement proper cache invalidation
   - Monitor cache hit rates

2. **AWS API Optimization**
   - Batch API calls where possible
   - Use appropriate time ranges
   - Implement retry logic with backoff

3. **Resource Optimization**
   - Right-size containers based on usage
   - Use horizontal pod autoscaling
   - Optimize Docker images for size

This deployment guide covers the major deployment scenarios. Choose the method that best fits your infrastructure and operational requirements.
# API Documentation - AWS Cost Explorer Dashboard

This document describes the REST API endpoints provided by the AWS Cost Explorer Dashboard.

## Base URL
```
http://localhost:8080/api
```

## Authentication

Currently, the API does not require authentication. In production environments, consider implementing:
- AWS Cognito integration
- API Gateway with API keys
- OAuth 2.0/OIDC
- Basic authentication

## Response Format

All API responses return JSON with the following structure:

**Success Response:**
```json
{
    "data": { ... },
    "status": "success",
    "timestamp": "2024-03-03T10:30:00Z"
}
```

**Error Response:**
```json
{
    "error": "Error message",
    "status": "error", 
    "timestamp": "2024-03-03T10:30:00Z",
    "code": "ERROR_CODE"
}
```

## Endpoints

### Health Check

Check the health status of the application.

**GET** `/health`

**Response:**
```json
{
    "status": "healthy",
    "timestamp": "2024-03-03T10:30:00Z",
    "version": "1.0.0",
    "uptime": 3600
}
```

**Status Codes:**
- `200 OK`: Service is healthy
- `503 Service Unavailable`: Service is unhealthy

---

### Get Dashboard Data

Retrieve complete dashboard data including cost summaries, account details, and service breakdowns.

**GET** `/data`

**Query Parameters:**
| Parameter | Type | Description | Default |
|-----------|------|-------------|---------|
| `refresh` | boolean | Force refresh from AWS APIs | `false` |
| `accounts` | string | Comma-separated list of account IDs to include | All accounts |

**Example Request:**
```bash
curl "http://localhost:8080/api/data?refresh=true&accounts=123456789012,123456789013"
```

**Response:**
```json
{
    "summary": {
        "total_accounts": 10,
        "total_current_cost": 15420.50,
        "total_previous_cost": 14230.25,
        "total_change": 1190.25,
        "total_change_percentage": 8.37,
        "last_updated": "2024-03-03T10:30:00Z"
    },
    "accounts": [
        {
            "account_id": "123456789012",
            "account_name": "production-account", 
            "current_cost": 8500.25,
            "previous_cost": 7800.50,
            "cost_change": 699.75,
            "cost_change_percentage": 8.97,
            "services": {
                "Amazon EC2": 3200.50,
                "Amazon RDS": 2100.75,
                "Amazon S3": 1100.25
            },
            "historical_data": [
                {
                    "month": "2024-01",
                    "month_name": "January 2024",
                    "cost": 7500.00,
                    "start_date": "2024-01-01",
                    "end_date": "2024-01-31"
                }
            ],
            "last_updated": "2024-03-03T10:25:00Z"
        }
    ],
    "top_services": {
        "Amazon EC2": 5200.50,
        "Amazon RDS": 3100.75,
        "Amazon S3": 2100.25,
        "AWS Lambda": 850.50,
        "Amazon CloudFront": 420.25
    },
    "metadata": {
        "cache_enabled": true,
        "accounts_configured": 15,
        "accounts_enabled": 12
    }
}
```

**Status Codes:**
- `200 OK`: Success
- `500 Internal Server Error`: AWS API error or configuration issue

---

### Get Account List

Retrieve list of all configured accounts with their current cost information.

**GET** `/accounts`

**Query Parameters:**
| Parameter | Type | Description | Default |
|-----------|------|-------------|---------|
| `enabled_only` | boolean | Return only enabled accounts | `false` |
| `sort_by` | string | Sort by: `name`, `cost`, `change` | `name` |
| `order` | string | Sort order: `asc`, `desc` | `asc` |

**Example Request:**
```bash
curl "http://localhost:8080/api/accounts?enabled_only=true&sort_by=cost&order=desc"
```

**Response:**
```json
[
    {
        "account_id": "123456789012",
        "account_name": "production-account",
        "current_cost": 8500.25,
        "previous_cost": 7800.50,
        "cost_change": 699.75,
        "cost_change_percentage": 8.97,
        "enabled": true,
        "last_updated": "2024-03-03T10:25:00Z"
    },
    {
        "account_id": "123456789013", 
        "account_name": "development-account",
        "current_cost": 1200.50,
        "previous_cost": 1100.25,
        "cost_change": 100.25,
        "cost_change_percentage": 9.11,
        "enabled": true,
        "last_updated": "2024-03-03T10:25:00Z"
    }
]
```

**Status Codes:**
- `200 OK`: Success
- `500 Internal Server Error`: Configuration error

---

### Force Data Refresh

Force a refresh of cost data from AWS APIs, bypassing cache.

**POST** `/refresh`

**Request Body (Optional):**
```json
{
    "accounts": ["123456789012", "123456789013"],
    "clear_cache": true
}
```

**Response:**
```json
{
    "status": "success",
    "message": "Data refreshed successfully",
    "accounts_processed": 10,
    "processing_time": 45.2,
    "data": {
        "summary": { ... },
        "accounts": [ ... ]
    }
}
```

**Status Codes:**
- `200 OK`: Refresh successful
- `400 Bad Request`: Invalid request parameters
- `500 Internal Server Error`: Refresh failed

---

### Get Account Details

Retrieve detailed information for a specific account.

**GET** `/accounts/{account_id}`

**Path Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `account_id` | string | 12-digit AWS account ID |

**Query Parameters:**
| Parameter | Type | Description | Default |
|-----------|------|-------------|---------|
| `include_services` | boolean | Include service breakdown | `true` |
| `include_history` | boolean | Include historical data | `true` |
| `months` | integer | Number of historical months (1-12) | `6` |

**Example Request:**
```bash
curl "http://localhost:8080/api/accounts/123456789012?include_services=true&months=3"
```

**Response:**
```json
{
    "account_id": "123456789012",
    "account_name": "production-account",
    "current_cost": 8500.25,
    "previous_cost": 7800.50,
    "cost_change": 699.75,
    "cost_change_percentage": 8.97,
    "services": {
        "Amazon EC2": 3200.50,
        "Amazon RDS": 2100.75,
        "Amazon S3": 1100.25,
        "AWS Lambda": 850.50,
        "Amazon CloudFront": 420.25
    },
    "historical_data": [
        {
            "month": "2024-01",
            "month_name": "January 2024", 
            "cost": 7500.00,
            "start_date": "2024-01-01",
            "end_date": "2024-01-31"
        },
        {
            "month": "2024-02",
            "month_name": "February 2024",
            "cost": 7800.50,
            "start_date": "2024-02-01", 
            "end_date": "2024-02-29"
        }
    ],
    "last_updated": "2024-03-03T10:25:00Z",
    "metadata": {
        "region": "us-east-1",
        "role_name": "CostExplorerRole",
        "enabled": true
    }
}
```

**Status Codes:**
- `200 OK`: Success
- `404 Not Found`: Account not found or not configured
- `500 Internal Server Error`: AWS API error

---

### Get Service Costs

Retrieve cost breakdown by AWS service across all accounts or for a specific account.

**GET** `/services`

**Query Parameters:**
| Parameter | Type | Description | Default |
|-----------|------|-------------|---------|
| `account_id` | string | Filter by specific account ID | All accounts |
| `start_date` | string | Start date (YYYY-MM-DD) | Last month start |
| `end_date` | string | End date (YYYY-MM-DD) | Last month end |
| `top_n` | integer | Return top N services (1-50) | `10` |

**Example Request:**
```bash
curl "http://localhost:8080/api/services?account_id=123456789012&top_n=5"
```

**Response:**
```json
{
    "services": {
        "Amazon EC2": {
            "total_cost": 5200.50,
            "accounts": {
                "123456789012": 3200.50,
                "123456789013": 2000.00
            },
            "percentage": 33.7
        },
        "Amazon RDS": {
            "total_cost": 3100.75,
            "accounts": {
                "123456789012": 2100.75,
                "123456789013": 1000.00
            },
            "percentage": 20.1
        }
    },
    "total_cost": 15420.50,
    "query_parameters": {
        "start_date": "2024-02-01",
        "end_date": "2024-02-29",
        "account_id": null,
        "top_n": 10
    }
}
```

**Status Codes:**
- `200 OK`: Success
- `400 Bad Request`: Invalid date format or parameters
- `500 Internal Server Error`: AWS API error

---

### Get Historical Trends

Retrieve historical cost trends for analysis and charting.

**GET** `/trends`

**Query Parameters:**
| Parameter | Type | Description | Default |
|-----------|------|-------------|---------|
| `account_ids` | string | Comma-separated account IDs | All accounts |
| `months` | integer | Number of months (1-24) | `12` |
| `granularity` | string | `daily`, `weekly`, `monthly` | `monthly` |
| `group_by` | string | `account`, `service`, `none` | `account` |

**Example Request:**
```bash
curl "http://localhost:8080/api/trends?months=6&granularity=monthly&group_by=account"
```

**Response:**
```json
{
    "trends": [
        {
            "period": "2023-09",
            "period_name": "September 2023",
            "total_cost": 12500.25,
            "accounts": {
                "123456789012": 7500.00,
                "123456789013": 5000.25
            }
        },
        {
            "period": "2023-10", 
            "period_name": "October 2023",
            "total_cost": 13200.50,
            "accounts": {
                "123456789012": 8000.25,
                "123456789013": 5200.25
            }
        }
    ],
    "analysis": {
        "trend_direction": "increasing",
        "average_monthly_cost": 13850.75,
        "highest_month": {
            "period": "2024-02",
            "cost": 15420.50
        },
        "lowest_month": {
            "period": "2023-09", 
            "cost": 12500.25
        },
        "total_change": 2920.25,
        "percentage_change": 23.36
    }
}
```

**Status Codes:**
- `200 OK`: Success  
- `400 Bad Request`: Invalid parameters
- `500 Internal Server Error`: Data processing error

## Error Codes

| Code | Description | Resolution |
|------|-------------|------------|
| `AWS_AUTH_ERROR` | AWS authentication failed | Check IAM roles and permissions |
| `AWS_API_ERROR` | AWS API call failed | Check service limits and connectivity |
| `CONFIG_ERROR` | Configuration file error | Verify config file format and content |
| `CACHE_ERROR` | Redis cache error | Check Redis connectivity |
| `VALIDATION_ERROR` | Request validation failed | Check request parameters |
| `ACCOUNT_NOT_FOUND` | Account not configured | Add account to configuration |
| `RATE_LIMIT_ERROR` | AWS API rate limit exceeded | Implement exponential backoff |

## Rate Limiting

The API implements rate limiting to prevent abuse:
- **General endpoints**: 60 requests per minute per IP
- **Refresh endpoint**: 10 requests per minute per IP  
- **Bulk operations**: 5 requests per minute per IP

Rate limit headers are included in responses:
```
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 45
X-RateLimit-Reset: 1677840000
```

## Caching

The API uses Redis for caching with the following TTL values:
- **Cost data**: 5 minutes
- **Service data**: 10 minutes  
- **Historical data**: 1 hour
- **Account metadata**: 24 hours

Cache can be bypassed using the `refresh=true` parameter.

## Monitoring and Metrics

The API exposes metrics at `/metrics` in Prometheus format:
- Request count by endpoint and status code
- Response time percentiles
- Cache hit/miss rates
- AWS API call statistics
- Error rates by type

Example metrics:
```
# HELP api_requests_total Total API requests
# TYPE api_requests_total counter
api_requests_total{endpoint="/data",status="200"} 1500

# HELP api_request_duration_seconds API request duration
# TYPE api_request_duration_seconds histogram
api_request_duration_seconds_bucket{endpoint="/data",le="0.1"} 100
```

## WebSocket Support (Future Enhancement)

Real-time updates via WebSocket connection:
```javascript
const ws = new WebSocket('ws://localhost:8080/ws/updates');
ws.onmessage = function(event) {
    const data = JSON.parse(event.data);
    // Handle real-time cost updates
};
```

## SDK and Client Libraries

Client libraries available for:
- **Python**: `pip install aws-cost-dashboard-client`
- **JavaScript**: `npm install aws-cost-dashboard-client`
- **Go**: `go get github.com/company/aws-cost-dashboard-client`

Example usage:
```python
from aws_cost_dashboard_client import DashboardClient

client = DashboardClient('http://localhost:8080')
data = client.get_dashboard_data()
```

## API Versioning

The API follows semantic versioning:
- Current version: `v1`
- Version header: `API-Version: v1`
- Future versions will maintain backward compatibility

## Security Considerations

1. **HTTPS Only**: Use HTTPS in production
2. **Input Validation**: All inputs are validated and sanitized
3. **CORS**: Configure allowed origins appropriately
4. **Authentication**: Implement authentication for production use
5. **Audit Logging**: All API calls are logged for security monitoring

## Testing the API

Use the provided test suite:
```bash
# Run API tests
pytest tests/test_api.py -v

# Test with curl
curl -X GET "http://localhost:8080/api/health" -H "Accept: application/json"
```

For more detailed testing, use the included Postman collection: `tests/postman/AWS Cost Dashboard API.json`
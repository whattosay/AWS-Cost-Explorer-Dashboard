"""
AWS Cost Analyzer - Dashboard Integration Version
Modified from the original report-based version to provide real-time data for dashboard.
"""

from datetime import datetime, timedelta, timezone
import boto3
import os
import logging
import yaml
from typing import Dict, List, Optional, Any
import json
from dataclasses import dataclass, asdict
import redis
from functools import wraps
import time

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class CostData:
    """Data class for cost information"""
    account_id: str
    account_name: str
    current_cost: float
    previous_cost: float
    cost_change: float
    cost_change_percentage: float
    services: Dict[str, float]
    historical_data: List[Dict[str, Any]]
    last_updated: str

@dataclass
class AccountConfig:
    """Data class for AWS account configuration"""
    id: str
    name: str
    role_name: str = "CostExplorerRole"
    region: str = "us-east-1"
    enabled: bool = True
    use_direct_credentials: bool = False  # Flag to use direct AWS credentials

class AWSCostAnalyzer:
    """
    AWS Cost Analyzer for dashboard integration with caching and real-time capabilities
    """
    
    def __init__(self, config_path: str = None):
        """Initialize the cost analyzer with configuration"""
        # Use test config if specified in environment, otherwise default
        if config_path is None:
            config_path = os.getenv('AWS_ACCOUNTS_CONFIG', 'config/aws_accounts.yaml')
        
        self.config_path = config_path
        self.accounts = self._load_account_config()
        self.redis_client = self._init_redis()
        self.cache_ttl = int(os.getenv('CACHE_TTL', 300))  # Use env var or default 5 minutes
        
        # Check if we're in testing mode with direct credentials
        self.testing_mode = os.getenv('TESTING_MODE', 'false').lower() == 'true'
        if self.testing_mode:
            logger.info("Running in testing mode with direct AWS credentials")
        
    def _load_account_config(self) -> List[AccountConfig]:
        """Load AWS account configuration from YAML file"""
        try:
            with open(self.config_path, 'r') as file:
                config = yaml.safe_load(file)
                accounts = []
                for account_data in config.get('accounts', []):
                    accounts.append(AccountConfig(**account_data))
                return accounts
        except FileNotFoundError:
            logger.warning(f"Config file {self.config_path} not found. Using default configuration.")
            return self._get_default_accounts()
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            return []
    
    def _get_default_accounts(self) -> List[AccountConfig]:
        """Fallback to hardcoded account list if config file is not available"""
        # This includes the accounts from the original script
        default_accounts = {
            "077672915540": "vonage-shared-corp-iampbpam-prd",
            "120569647746": "vonage-shared-corp-vsavau-prd",
            "124957722837": "aws-vng-corp-apps-dev",
            # Add more accounts as needed...
        }
        
        return [
            AccountConfig(id=account_id, name=name) 
            for account_id, name in default_accounts.items()
        ]
    
    def _init_redis(self) -> Optional[redis.Redis]:
        """Initialize Redis connection for caching"""
        try:
            redis_url = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
            client = redis.from_url(redis_url)
            client.ping()  # Test connection
            logger.info("Redis connection established")
            return client
        except Exception as e:
            logger.warning(f"Redis not available: {e}. Caching disabled.")
            return None
    
    def assume_role(self, account_id: str, role_name: str = "CostExplorerRole", 
                   region: str = "us-east-1") -> Optional[Dict[str, Any]]:
        """
        Assume a role in the specified AWS account
        
        Args:
            account_id: AWS Account ID
            role_name: Role name to assume
            region: AWS region
            
        Returns:
            AWS credentials for the assumed role or None if failed
        """
        try:
            sts_client = boto3.client('sts', region_name=region)
            role_arn = f"arn:aws:iam::{account_id}:role/{role_name}"
            
            response = sts_client.assume_role(
                RoleArn=role_arn,
                RoleSessionName=f"CostAnalyzer-{account_id}-{int(time.time())}"
            )
            
            credentials = response['Credentials']
            return {
                'aws_access_key_id': credentials['AccessKeyId'],
                'aws_secret_access_key': credentials['SecretAccessKey'],
                'aws_session_token': credentials['SessionToken'],
                'region_name': region
            }
        except Exception as e:
            logger.error(f"Failed to assume role in account {account_id}: {e}")
            return None
    
    def get_cost_data(self, account_config: AccountConfig, start_date: str, end_date: str,
                     granularity: str = 'DAILY', group_by: Optional[List] = None) -> Dict[str, Any]:
        """
        Retrieve AWS cost data for a specified account and time period
        
        Args:
            account_config: Account configuration object
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
            granularity: Data granularity (DAILY, MONTHLY, etc.)
            group_by: Optional list of dimensions to group by
            
        Returns:
            AWS Cost Explorer response or empty dict if failed
        """
        # Cache key for this specific request
        cache_key = f"cost_data:{account_config.id}:{start_date}:{end_date}:{granularity}"
        
        # Try to get from cache first
        if self.redis_client:
            try:
                cached = self.redis_client.get(cache_key)
                if cached:
                    logger.info(f"Cache hit for {cache_key}")
                    return json.loads(cached)
            except Exception as e:
                logger.warning(f"Cache read error: {e}")
        
        try:
            # Get credentials based on account configuration
            if account_config.use_direct_credentials:
                # Use direct AWS credentials from environment
                credentials = {
                    'region_name': account_config.region
                }
                # boto3 will automatically use AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY from env
            else:
                # Use role assumption
                credentials = self.assume_role(account_config.id, account_config.role_name, account_config.region)
                if not credentials:
                    return {}
            
            ce_client = boto3.client('ce', **credentials)
            
            params = {
                'TimePeriod': {
                    'Start': start_date,
                    'End': end_date
                },
                'Granularity': granularity,
                'Metrics': ['UnblendedCost']
            }
            
            if group_by:
                params['GroupBy'] = group_by
            
            response = ce_client.get_cost_and_usage(**params)
            
            # Cache the result
            if self.redis_client:
                try:
                    self.redis_client.setex(cache_key, self.cache_ttl, json.dumps(response, default=str))
                    logger.info(f"Cached result for {cache_key}")
                except Exception as e:
                    logger.warning(f"Cache write error: {e}")
            
            return response
            
        except Exception as e:
            logger.error(f"Failed to get cost data for account {account_config.name}: {e}")
            return {}
    
    def calculate_total_cost(self, cost_data: Dict[str, Any]) -> float:
        """Calculate the total cost from cost data response"""
        if not cost_data or 'ResultsByTime' not in cost_data:
            return 0.0
            
        return sum(
            float(period['Total']['UnblendedCost']['Amount']) 
            for period in cost_data['ResultsByTime']
        )
    
    def get_service_costs(self, account_config: AccountConfig, start_date: str, end_date: str) -> Dict[str, float]:
        """Get cost breakdown by AWS service for an account"""
        group_by = [{'Type': 'DIMENSION', 'Key': 'SERVICE'}]
        cost_data = self.get_cost_data(account_config, start_date, end_date, 'MONTHLY', group_by)
        
        if not cost_data.get('ResultsByTime'):
            return {}
        
        services = {}
        for period in cost_data['ResultsByTime']:
            for group in period.get('Groups', []):
                service_name = group['Keys'][0] if group['Keys'] else 'Unknown'
                cost = float(group['Metrics']['UnblendedCost']['Amount'])
                services[service_name] = services.get(service_name, 0) + cost
        
        return services
    
    def get_historical_costs(self, account_config: AccountConfig, months: int = 6) -> List[Dict[str, Any]]:
        """Get historical cost data for the specified number of months"""
        historical_data = []
        today = datetime.now()
        
        for i in range(months):
            # Calculate month boundaries
            month_end = (today.replace(day=1) - timedelta(days=1))
            month_start = month_end.replace(day=1)
            
            if i > 0:
                for _ in range(i):
                    month_end = (month_start - timedelta(days=1))
                    month_start = month_end.replace(day=1)
            
            cost_data = self.get_cost_data(
                account_config,
                month_start.strftime('%Y-%m-%d'),
                month_end.strftime('%Y-%m-%d'),
                'MONTHLY'
            )
            
            total_cost = self.calculate_total_cost(cost_data)
            
            historical_data.append({
                'month': month_start.strftime('%Y-%m'),
                'month_name': month_start.strftime('%B %Y'),
                'cost': total_cost,
                'start_date': month_start.strftime('%Y-%m-%d'),
                'end_date': month_end.strftime('%Y-%m-%d')
            })
            
            # Move to previous month
            today = month_start - timedelta(days=1)
        
        return list(reversed(historical_data))  # Return chronologically
    
    def get_account_cost_summary(self, account: AccountConfig) -> CostData:
        """Get comprehensive cost summary for a single account"""
        today = datetime.now()
        
        # Current month (complete previous month to avoid partial data)
        current_month_end = (today.replace(day=1) - timedelta(days=1)).strftime('%Y-%m-%d')
        current_month_start = (today.replace(day=1) - timedelta(days=1)).replace(day=1).strftime('%Y-%m-%d')
        
        # Previous month for comparison
        prev_month_end = (datetime.strptime(current_month_start, '%Y-%m-%d') - timedelta(days=1)).strftime('%Y-%m-%d')
        prev_month_start = (datetime.strptime(prev_month_end, '%Y-%m-%d')).replace(day=1).strftime('%Y-%m-%d')
        
        # Get cost data
        current_cost_data = self.get_cost_data(account, current_month_start, current_month_end, 'MONTHLY')
        previous_cost_data = self.get_cost_data(account, prev_month_start, prev_month_end, 'MONTHLY')
        
        current_cost = self.calculate_total_cost(current_cost_data)
        previous_cost = self.calculate_total_cost(previous_cost_data)
        
        # Calculate change
        cost_change = current_cost - previous_cost
        cost_change_percentage = (cost_change / previous_cost * 100) if previous_cost > 0 else 0
        
        # Get service breakdown
        services = self.get_service_costs(account, current_month_start, current_month_end)
        
        # Get historical data
        historical_months = int(os.getenv('HISTORICAL_MONTHS', 6))
        historical_data = self.get_historical_costs(account, historical_months)
        
        return CostData(
            account_id=account.id,
            account_name=account.name,
            current_cost=current_cost,
            previous_cost=previous_cost,
            cost_change=cost_change,
            cost_change_percentage=cost_change_percentage,
            services=services,
            historical_data=historical_data,
            last_updated=datetime.now().isoformat()
        )
    
    def get_all_accounts_summary(self) -> List[CostData]:
        """Get cost summary for all configured accounts"""
        summaries = []
        
        for account in self.accounts:
            if not account.enabled:
                continue
                
            logger.info(f"Processing account: {account.name} ({account.id})")
            try:
                summary = self.get_account_cost_summary(account)
                summaries.append(summary)
            except Exception as e:
                logger.error(f"Failed to process account {account.name}: {e}")
                continue
        
        return summaries
    
    def get_dashboard_data(self) -> Dict[str, Any]:
        """Get formatted data for dashboard consumption"""
        summaries = self.get_all_accounts_summary()
        
        # Calculate totals
        total_current = sum(s.current_cost for s in summaries)
        total_previous = sum(s.previous_cost for s in summaries)
        total_change = total_current - total_previous
        total_change_percentage = (total_change / total_previous * 100) if total_previous > 0 else 0
        
        # Aggregate service costs
        all_services = {}
        for summary in summaries:
            for service, cost in summary.services.items():
                all_services[service] = all_services.get(service, 0) + cost
        
        # Sort services by cost
        top_services = dict(sorted(all_services.items(), key=lambda x: x[1], reverse=True)[:10])
        
        return {
            'summary': {
                'total_accounts': len(summaries),
                'total_current_cost': total_current,
                'total_previous_cost': total_previous,
                'total_change': total_change,
                'total_change_percentage': total_change_percentage,
                'last_updated': datetime.now().isoformat()
            },
            'accounts': [asdict(s) for s in summaries],
            'top_services': top_services,
            'metadata': {
                'cache_enabled': self.redis_client is not None,
                'accounts_configured': len(self.accounts),
                'accounts_enabled': len([a for a in self.accounts if a.enabled])
            }
        }
    
    def clear_cache(self, pattern: str = "aws_cost:*"):
        """Clear cached data matching pattern"""
        if not self.redis_client:
            return False
            
        try:
            keys = self.redis_client.keys(pattern)
            if keys:
                self.redis_client.delete(*keys)
                logger.info(f"Cleared {len(keys)} cache entries")
            return True
        except Exception as e:
            logger.error(f"Failed to clear cache: {e}")
            return False

# Global instance for use in other modules
cost_analyzer = AWSCostAnalyzer()

if __name__ == "__main__":
    # Test the analyzer
    analyzer = AWSCostAnalyzer()
    dashboard_data = analyzer.get_dashboard_data()
    print(json.dumps(dashboard_data, indent=2, default=str))
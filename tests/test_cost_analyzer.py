"""
Basic tests for AWS Cost Analyzer Dashboard
"""

import pytest
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from aws_cost_analyzer import AWSCostAnalyzer, AccountConfig


class TestAWSCostAnalyzer:
    """Test the AWS Cost Analyzer class"""
    
    def test_analyzer_initialization(self):
        """Test that analyzer can be initialized"""
        # Use a non-existent config path to test fallback
        analyzer = AWSCostAnalyzer(config_path="non_existent_config.yaml")
        assert analyzer is not None
        assert isinstance(analyzer.accounts, list)
    
    def test_account_config_creation(self):
        """Test AccountConfig data class"""
        account = AccountConfig(
            id="123456789012",
            name="test-account"
        )
        assert account.id == "123456789012"
        assert account.name == "test-account"
        assert account.role_name == "CostExplorerRole"  # default
        assert account.region == "us-east-1"  # default
        assert account.enabled is True  # default
    
    def test_calculate_total_cost_empty_data(self):
        """Test cost calculation with empty data"""
        analyzer = AWSCostAnalyzer()
        
        # Test with empty dict
        assert analyzer.calculate_total_cost({}) == 0.0
        
        # Test with missing ResultsByTime
        assert analyzer.calculate_total_cost({"SomeOtherKey": "value"}) == 0.0
    
    def test_calculate_total_cost_with_data(self):
        """Test cost calculation with sample data"""
        analyzer = AWSCostAnalyzer()
        
        sample_data = {
            "ResultsByTime": [
                {
                    "Total": {
                        "UnblendedCost": {
                            "Amount": "100.50"
                        }
                    }
                },
                {
                    "Total": {
                        "UnblendedCost": {
                            "Amount": "250.25"
                        }
                    }
                }
            ]
        }
        
        total = analyzer.calculate_total_cost(sample_data)
        assert total == 350.75


class TestConfiguration:
    """Test configuration handling"""
    
    def test_default_accounts_fallback(self):
        """Test that default accounts are used when config file missing"""
        analyzer = AWSCostAnalyzer(config_path="missing_file.yaml")
        accounts = analyzer._get_default_accounts()
        
        assert len(accounts) > 0
        assert all(isinstance(acc, AccountConfig) for acc in accounts)
        assert all(acc.id and acc.name for acc in accounts)


if __name__ == "__main__":
    # Run tests directly
    pytest.main([__file__, "-v"])
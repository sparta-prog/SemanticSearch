"""
Production Configuration Management
Centralized configuration with environment-based settings
"""

import os
from pathlib import Path
from typing import Dict, Any
import json
from dataclasses import dataclass, asdict


@dataclass
class DatabaseConfig:
    """Database/file storage configuration"""
    questions_path: str = "data/questions.json"
    embeddings_path: str = "data/embeddings.npy"
    backup_dir: str = "backups"
    auto_backup: bool = True
    backup_retention_days: int = 30


@dataclass
class ModelConfig:
    """Embedding model configuration"""
    model_name: str = "all-MiniLM-L6-v2"
    batch_size: int = 32
    max_seq_length: int = 256
    use_gpu: bool = False


@dataclass
class SearchConfig:
    """Search behavior configuration"""
    default_top_k: int = 10
    min_similarity_threshold: float = 0.0
    max_results: int = 100
    enable_caching: bool = True
    cache_ttl_seconds: int = 300  # 5 minutes


@dataclass
class LoggingConfig:
    """Logging configuration"""
    log_level: str = "INFO"
    log_dir: str = "logs"
    max_log_size_mb: int = 10
    backup_count: int = 5
    daily_rotation: bool = True
    console_output: bool = True


@dataclass
class PerformanceConfig:
    """Performance and monitoring configuration"""
    enable_metrics: bool = True
    metrics_interval_seconds: int = 60
    slow_query_threshold_ms: int = 100
    enable_profiling: bool = False


@dataclass
class SecurityConfig:
    """Security configuration"""
    enable_input_validation: bool = True
    max_query_length: int = 1000
    rate_limit_enabled: bool = False
    rate_limit_per_minute: int = 60


class Config:
    """
    Central configuration management
    Loads settings from environment variables or config file
    """
    
    def __init__(self, env: str = None):
        """
        Initialize configuration
        
        Args:
            env: Environment name (development, staging, production)
                 If None, reads from ENVIRONMENT variable or defaults to 'development'
        """
        self.env = env or os.getenv('ENVIRONMENT', 'development')
        
        # Initialize all config sections
        self.database = DatabaseConfig()
        self.model = ModelConfig()
        self.search = SearchConfig()
        self.logging = LoggingConfig()
        self.performance = PerformanceConfig()
        self.security = SecurityConfig()
        
        # Load environment-specific overrides
        self._load_from_environment()
        self._load_from_file()
        
        # Apply environment-specific defaults
        self._apply_environment_defaults()
    
    def _load_from_environment(self):
        """Load configuration from environment variables"""
        # Database
        if os.getenv('QUESTIONS_PATH'):
            self.database.questions_path = os.getenv('QUESTIONS_PATH')
        if os.getenv('EMBEDDINGS_PATH'):
            self.database.embeddings_path = os.getenv('EMBEDDINGS_PATH')
        
        # Model
        if os.getenv('MODEL_NAME'):
            self.model.model_name = os.getenv('MODEL_NAME')
        if os.getenv('USE_GPU'):
            self.model.use_gpu = os.getenv('USE_GPU').lower() == 'true'
        
        # Logging
        if os.getenv('LOG_LEVEL'):
            self.logging.log_level = os.getenv('LOG_LEVEL')
        if os.getenv('LOG_DIR'):
            self.logging.log_dir = os.getenv('LOG_DIR')
    
    def _load_from_file(self):
        """Load configuration from JSON file if exists"""
        config_file = f"config/{self.env}.json"
        
        if os.path.exists(config_file):
            try:
                with open(config_file, 'r') as f:
                    config_data = json.load(f)
                
                # Update configurations
                if 'database' in config_data:
                    self._update_dataclass(self.database, config_data['database'])
                if 'model' in config_data:
                    self._update_dataclass(self.model, config_data['model'])
                if 'search' in config_data:
                    self._update_dataclass(self.search, config_data['search'])
                if 'logging' in config_data:
                    self._update_dataclass(self.logging, config_data['logging'])
                if 'performance' in config_data:
                    self._update_dataclass(self.performance, config_data['performance'])
                if 'security' in config_data:
                    self._update_dataclass(self.security, config_data['security'])
                    
            except Exception as e:
                print(f"Warning: Could not load config file {config_file}: {e}")
    
    def _update_dataclass(self, obj, data: Dict):
        """Update dataclass fields from dictionary"""
        for key, value in data.items():
            if hasattr(obj, key):
                setattr(obj, key, value)
    
    def _apply_environment_defaults(self):
        """Apply environment-specific default settings"""
        if self.env == 'production':
            # Production settings
            self.logging.log_level = 'INFO'
            self.logging.console_output = False
            self.performance.enable_metrics = True
            self.security.rate_limit_enabled = True
            self.database.auto_backup = True
            
        elif self.env == 'development':
            # Development settings
            self.logging.log_level = 'DEBUG'
            self.logging.console_output = True
            self.performance.enable_profiling = True
            self.security.rate_limit_enabled = False
            
        elif self.env == 'staging':
            # Staging settings (similar to production but with more logging)
            self.logging.log_level = 'DEBUG'
            self.logging.console_output = True
            self.performance.enable_metrics = True
            self.security.rate_limit_enabled = True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary"""
        return {
            'environment': self.env,
            'database': asdict(self.database),
            'model': asdict(self.model),
            'search': asdict(self.search),
            'logging': asdict(self.logging),
            'performance': asdict(self.performance),
            'security': asdict(self.security)
        }
    
    def save_to_file(self, filepath: str = None):
        """
        Save current configuration to JSON file
        
        Args:
            filepath: Path to save config. If None, uses config/{env}.json
        """
        if filepath is None:
            os.makedirs('config', exist_ok=True)
            filepath = f"config/{self.env}.json"
        
        with open(filepath, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)
        
        print(f"Configuration saved to {filepath}")
    
    def validate(self) -> bool:
        """
        Validate configuration settings
        
        Returns:
            True if valid, False otherwise
        """
        errors = []
        
        # Validate paths exist
        if not os.path.exists(os.path.dirname(self.database.questions_path)):
            errors.append(f"Questions directory does not exist: {self.database.questions_path}")
        
        # Validate log level
        valid_log_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if self.logging.log_level not in valid_log_levels:
            errors.append(f"Invalid log level: {self.logging.log_level}")
        
        # Validate thresholds
        if not 0 <= self.search.min_similarity_threshold <= 1:
            errors.append(f"Invalid similarity threshold: {self.search.min_similarity_threshold}")
        
        if self.security.max_query_length < 1:
            errors.append(f"Invalid max query length: {self.security.max_query_length}")
        
        if errors:
            print("Configuration validation errors:")
            for error in errors:
                print(f"  - {error}")
            return False
        
        return True


# Singleton instance
_config_instance = None


def get_config(env: str = None) -> Config:
    """
    Get configuration instance (singleton)
    
    Args:
        env: Environment name
    
    Returns:
        Config instance
    """
    global _config_instance
    
    if _config_instance is None:
        _config_instance = Config(env)
    
    return _config_instance


# Example configuration files
EXAMPLE_PRODUCTION_CONFIG = {
    "environment": "production",
    "database": {
        "questions_path": "/var/data/questions.json",
        "embeddings_path": "/var/data/embeddings.npy",
        "backup_dir": "/var/backups",
        "auto_backup": True,
        "backup_retention_days": 30
    },
    "model": {
        "model_name": "all-MiniLM-L6-v2",
        "batch_size": 64,
        "use_gpu": True
    },
    "search": {
        "default_top_k": 10,
        "min_similarity_threshold": 0.3,
        "enable_caching": True
    },
    "logging": {
        "log_level": "INFO",
        "log_dir": "/var/log/question_retrieval",
        "console_output": False
    },
    "performance": {
        "enable_metrics": True,
        "slow_query_threshold_ms": 100
    },
    "security": {
        "rate_limit_enabled": True,
        "rate_limit_per_minute": 100
    }
}


EXAMPLE_DEVELOPMENT_CONFIG = {
    "environment": "development",
    "database": {
        "questions_path": "data/questions.json",
        "embeddings_path": "data/embeddings.npy",
        "auto_backup": False
    },
    "model": {
        "model_name": "all-MiniLM-L6-v2",
        "use_gpu": False
    },
    "logging": {
        "log_level": "DEBUG",
        "console_output": True
    },
    "security": {
        "rate_limit_enabled": False
    }
}


if __name__ == "__main__":
    # Example usage
    print("Production Configuration Example:")
    print("=" * 70)
    
    # Create production config
    prod_config = Config('production')
    print(f"Environment: {prod_config.env}")
    print(f"Log Level: {prod_config.logging.log_level}")
    print(f"Model: {prod_config.model.model_name}")
    print(f"Rate Limiting: {prod_config.security.rate_limit_enabled}")
    
    # Validate
    is_valid = prod_config.validate()
    print(f"\nConfiguration valid: {is_valid}")
    
    # Save example configs
    os.makedirs('config', exist_ok=True)
    
    with open('config/production.example.json', 'w') as f:
        json.dump(EXAMPLE_PRODUCTION_CONFIG, f, indent=2)
    
    with open('config/development.example.json', 'w') as f:
        json.dump(EXAMPLE_DEVELOPMENT_CONFIG, f, indent=2)
    
    print("\n✓ Example configuration files created in config/")

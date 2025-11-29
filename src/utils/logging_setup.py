import logging
import logging.handlers
import yaml
import os

def setup_logging():
    """
    Sets up logging based on the configuration in config.yaml.
    """
    config_path = os.path.join(os.path.dirname(__file__), '..', '..', 'config', 'config.yaml')
    
    with open(config_path, 'r') as f:
        config = yaml.safe_load(f)
        
    log_config = config['logging']
    log_path_config = config['paths']
    
    log_dir = log_path_config['logs']
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
        
    log_file = os.path.join(log_dir, f"{config['project']['name']}.log")
    
    logger = logging.getLogger()
    logger.setLevel(log_config['level'].upper())
    
    formatter = logging.Formatter(log_config['format'])
    
    # Console Handler
    ch = logging.StreamHandler()
    ch.setFormatter(formatter)
    logger.addHandler(ch)
    
    # Rotating File Handler
    max_bytes = log_config['file_rotation_mb'] * 1024 * 1024
    fh = logging.handlers.RotatingFileHandler(
        log_file, 
        maxBytes=max_bytes, 
        backupCount=log_config['backup_count']
    )
    fh.setFormatter(formatter)
    logger.addHandler(fh)
    
    logging.info("Logging setup complete.")
    return logger


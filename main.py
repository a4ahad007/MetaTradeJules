import logging
import yaml
from src.utils.logging_setup import setup_logging

def main():
    """
    Main function to run the application.
    """
    logger = setup_logging()
    
    logger.info("Starting the EURUSD_GBC application.")
    
    # Test loading the config file
    try:
        with open('config/config.yaml', 'r') as f:
            config = yaml.safe_load(f)
        logger.info("Config file loaded successfully.")
        logger.debug(f"Project name from config: {config['project']['name']}")
    except Exception as e:
        logger.error(f"Failed to load or parse config file: {e}")
        return

    logger.warning("This is a test warning message.")
    logger.error("This is a test error message.")
    logger.info("Application finished.")

if __name__ == "__main__":
    main()

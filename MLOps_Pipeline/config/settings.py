# MLOps_Pipeline/config/settings.py
"""
Application settings - imports paths from paths.py
"""
from MLOps_Pipeline.config.paths import (
    DATA_DIR, MOD56_RAW_DIR, MOD1000_RAW_DIR, 
    MOD80_OUTPUT_DIR, ensure_data_dirs
)

# Application constants
APP_NAME = "MLOps Pipeline"
VERSION = "0.1.0"

# Processing settings
BATCH_SIZE = 1000
MAX_WORKERS = 4 
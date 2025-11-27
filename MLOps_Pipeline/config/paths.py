from pathlib import Path
import os
from typing import List

# Base paths - using resolve() for robustness
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("MODULE_A_DATA_DIR", PROJECT_ROOT / "data"))

# Input paths
MOD1000_RAW_DIR = DATA_DIR / "inputs" / "mod1000" / "raw"
MOD1000_PROCESSED_DIR = DATA_DIR / "inputs" / "mod1000" / "processed"
MOD56_RAW_DIR = DATA_DIR / "inputs" / "mod56" / "raw"
MOD56_PROCESSED_DIR = DATA_DIR / "inputs" / "mod56" / "processed"

# Output paths
MOD80_OUTPUT_DIR = DATA_DIR / "outputs" / "mod80"

# Model paths
MODELS_DIR = PROJECT_ROOT / "models"
TRAINED_MODELS_DIR = MODELS_DIR / "trained"

_DEFAULT_DIRS = [
    MOD1000_RAW_DIR, MOD1000_PROCESSED_DIR,
    MOD56_RAW_DIR, MOD56_PROCESSED_DIR,
    MOD80_OUTPUT_DIR, TRAINED_MODELS_DIR,
]

def ensure_data_dirs(dirs: List[Path] = _DEFAULT_DIRS) -> None:
    """Create data directories if they don't exist. Call from app entrypoints."""
    for path in dirs:
        path.mkdir(parents=True, exist_ok=True) 
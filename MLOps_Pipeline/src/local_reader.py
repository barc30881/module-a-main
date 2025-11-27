import json
from pathlib import Path
from typing import Any, List, Dict, Union
from MLOps_Pipeline.config.mod1000_schema import MOD1000Input
from MLOps_Pipeline.config.mod56_schema import MOD56Input

class LocalJSONReader:
    def _read_json(self, file_path: Path, data_type: str = "Unknown") -> Union[Dict[str, Any], List[Any]]:
        """Read JSON file with error handling."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(f"{data_type} file not found: {file_path}")
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in {data_type} file {file_path}: {e}")

    def read_mod1000_json(self, file_path: Union[str, Path]) -> List[Dict[str, Any]]:
        """Read MOD1000 JSON file and return raw data."""
        data = self._read_json(Path(file_path), "MOD1000")
        return data if isinstance(data, list) else data.get('properties', [])

    def read_mod56_json(self, file_path: Union[str, Path]) -> Dict[str, Any]:
        """Read MOD56 JSON file and return raw data."""
        return self._read_json(Path(file_path), "MOD56")

    def read_mod1000_validated(self, file_path: Union[str, Path]) -> MOD1000Input:
        """Read and validate MOD1000 JSON file, handling both list and dict formats."""
        data = self._read_json(Path(file_path), "MOD1000")
        
        # Handle case where file contains a raw list of properties
        if isinstance(data, list):
            data = {"properties": data}
        
        return MOD1000Input.model_validate(data)

    def read_mod56_validated(self, file_path: Union[str, Path]) -> MOD56Input:
        """Read and validate MOD56 JSON file."""
        data = self._read_json(Path(file_path), "MOD56")
        return MOD56Input.model_validate(data)
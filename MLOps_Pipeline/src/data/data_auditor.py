# NEW: Comprehensive data quality assessment for AI92 MOD ecosystem
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
from typing import Dict, List, Any

from pydantic import ValidationError
from MLOps_Pipeline.src.local_reader import LocalJSONReader
from MLOps_Pipeline.config.mod1000_schema import MOD1000Input, MOD1000Property
from MLOps_Pipeline.config.mod56_schema import MOD56Input, MOD56Product

logger = logging.getLogger(__name__)

class DataAuditor:
    """Phase 1: Comprehensive MOD data audit for AI92 project"""
    
    def __init__(self) -> None:
        self.reader = LocalJSONReader()
        self.logger = logger
    
    def conduct_comprehensive_audit(self, data_sources: Dict[str, Path]) -> Dict[str, Any]:
        """Conduct comprehensive audit of all MOD data sources"""
        results: Dict[str, Any] = {}
        
        for mod, path in data_sources.items():
            try:
                results[mod] = self._audit_single_mod(path, mod)
            except Exception as e:
                self.logger.exception("Audit failed for %s", mod)
                results[mod] = {"error": str(e)}
        
        return {
            "audit_timestamp": datetime.now(timezone.utc).isoformat(),
            "summary": {"total_mods_audited": len(results)},
            "detailed_results": results,
        }
    
    def _audit_single_mod(self, path: Path, mod: str) -> Dict[str, Any]:
        """Audit a single MOD data source"""
        if mod == "MOD1000":
            return self._audit_mod1000(path)
        elif mod == "MOD56":
            return self._audit_mod56(path)
        elif mod == "MOD702":
            return self._audit_mod702(path)
        else:
            raise ValueError(f"Unsupported MOD: {mod}")
    
    def _audit_mod1000(self, path: Path) -> Dict[str, Any]:
        """Audit MOD1000 real estate data"""
        raw = self.reader.read_mod1000_json(path)
        
        try:
            validated = self.reader.read_mod1000_validated(path)
            items: List[MOD1000Property] = validated.properties
            compliance = {"compliance_score": 1.0, "schema_errors": []}
        except ValidationError as e:
            items = []
            compliance = {"compliance_score": 0.0, "schema_errors": e.errors()}
        
        record_count = len(items) if items else len(raw)
        
        return {
            "record_count": record_count,
            "completeness_score": self._completeness_mod1000(items) if items else 0.0,
            "consistency_score": self._consistency_mod1000(items) if items else 0.0,
            "schema_compliance": compliance,
        }
    
    def _audit_mod56(self, path: Path) -> Dict[str, Any]:
        """Audit MOD56 e-commerce data"""
        raw = self.reader.read_mod56_json(path)
        
        try:
            validated = self.reader.read_mod56_validated(path)
            items: List[MOD56Product] = validated.products
            compliance = {"compliance_score": 1.0, "schema_errors": []}
        except ValidationError as e:
            items = []
            compliance = {"compliance_score": 0.0, "schema_errors": e.errors()}
        
        record_count = len(items) if items else len(raw.get("products", []))
        
        return {
            "record_count": record_count,
            "completeness_score": self._completeness_mod56(items) if items else 0.0,
            "consistency_score": self._consistency_mod56(items) if items else 0.0,
            "schema_compliance": compliance,
        }
    
    def _audit_mod702(self, path: Path) -> Dict[str, Any]:
        """Basic raw audit for MOD702 until schema is implemented"""
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception as e:
            self.logger.exception("Failed to read MOD702")
            return {"error": str(e)}
        
        records = data.get("new_brands", [])
        
        # Minimal heuristic completeness/consistency (no schema yet)
        completeness = self._presence_fraction(records, required_keys=["brand_name", "supplier_id"])
        consistency = self._nonnegative_fraction(records, numeric_keys=["product_count"])
        
        return {
            "record_count": len(records),
            "completeness_score": completeness,
            "consistency_score": consistency,
            "schema_compliance": {"compliance_score": 0.0, "schema_errors": ["MOD702 schema not integrated"]},
        }
    
    def _presence_fraction(self, items: List[dict], required_keys: List[str]) -> float:
        """Calculate presence fraction for required keys"""
        if not items:
            return 0.0
        
        total = len(items) * len(required_keys)
        filled = sum(1 for it in items for k in required_keys if it.get(k) not in (None, "", [], {}))
        
        return filled / total if total else 0.0
    
    def _nonnegative_fraction(self, items: List[dict], numeric_keys: List[str]) -> float:
        """Calculate fraction of non-negative numeric values"""
        if not items:
            return 0.0
        
        total = len(items) * len(numeric_keys)
        ok = 0
        
        for it in items:
            for k in numeric_keys:
                try:
                    value = it.get(k, 0)
                    if value is None:
                        value = 0
                    ok += int(float(value) >= 0)
                except (ValueError, TypeError):
                    pass
        
        return ok / total if total else 0.0
    
    def _completeness_mod1000(self, props: List[MOD1000Property]) -> float:
        """Calculate completeness score for MOD1000 properties"""
        keys = ["price", "bedrooms", "bathrooms", "location_details", "floor_plan_details", "furniture_details", "gallery"]
        total = len(props) * len(keys)
        if total == 0:
            return 0.0
        
        filled = 0
        for p in props:
            for k in keys:
                v = getattr(p, k, None)
                filled += int(v not in (None, "", [], {}))
        
        return filled / total
    
    def _consistency_mod1000(self, props: List[MOD1000Property]) -> float:
        """Calculate consistency score for MOD1000 properties"""
        checks = ok = 0
        for p in props:
            checks += 4
            ok += int((p.price or 0) >= 0)
            ok += int((p.bedrooms or 0) >= 0)
            ok += int((p.bathrooms or 0) >= 0)
            ok += int(bool(getattr(p.location_details, "address", "")))
        
        return ok / checks if checks else 0.0
    
    def _completeness_mod56(self, products: List[MOD56Product]) -> float:
        """Calculate completeness score for MOD56 products"""
        keys = ["name", "category", "pricing", "inventory"]
        total = len(products) * len(keys)
        if total == 0:
            return 0.0
        
        filled = 0
        for pr in products:
            for k in keys:
                v = getattr(pr, k, None)
                filled += int(v not in (None, "", [], {}))
        
        return filled / total
    
    def _consistency_mod56(self, products: List[MOD56Product]) -> float:
        """Calculate consistency score for MOD56 products"""
        checks = ok = 0
        for pr in products:
            sp = pr.pricing.selling_price or 0
            cp = pr.pricing.cost_price or 0
            q = pr.inventory.stock_quantity or 0
            
            checks += 3
            ok += int(sp >= 0)
            ok += int(cp >= 0)
            ok += int(q >= 0)
        
        return ok / checks if checks else 0.0
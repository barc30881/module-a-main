"""
Product Submission Endpoints
Submit product data from various sources (CSV, XLSX, JSON, Form, API)
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlmodel import Session
from typing import Dict, Any, Optional, List
import uuid
import json
import io
import os
import sys
import logging
from datetime import datetime

from app.core.database import get_session
from app.core.auth import get_current_user
from app.models.job import Job, JobStatus

from MLOps_Pipeline.config.module_a_input_schema import (
    ModuleAStandardProduct,
    ModuleAInputBatch,
    InputSource,
    ProductCategory,
    ProductStatus,
    PriceType
)
from MLOps_Pipeline.config.schema_converters import ConverterFactory
from MLOps_Pipeline.config.data_validators import DataValidator, BatchValidator, ValidationResult
from MLOps_Pipeline.config.module_a_config import ModuleAConfig

# Import worker tasks
from worker.tasks import process_products_batch, process_mod56_to_mod80

router = APIRouter(prefix="/api/v1/products", tags=["products"])

# Initialize logger
logger = logging.getLogger(__name__)

# Constants
MAX_FILE_SIZE = ModuleAConfig.MAX_FILE_SIZE_MB * 1024 * 1024  # Convert MB to bytes
MAX_BATCH_SIZE = ModuleAConfig.MAX_BATCH_SIZE
ALLOWED_UPLOAD_EXTENSIONS = ModuleAConfig.ALLOWED_UPLOAD_EXTENSIONS
MAX_JSON_PAYLOAD_SIZE = ModuleAConfig.MAX_JSON_PAYLOAD_MB * 1024 * 1024  # Convert MB to bytes
JOB_DATA_TRUNCATE_BYTES = ModuleAConfig.JOB_DATA_TRUNCATE_KB * 1024  # Convert KB to bytes


def validate_file_size(file: UploadFile) -> None:
    """Validate uploaded file size"""
    file.file.seek(0, 2)  # Seek to end
    file_size = file.file.tell()
    file.file.seek(0)  # Reset to start
    
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size {file_size} bytes exceeds maximum allowed size of {MAX_FILE_SIZE} bytes ({ModuleAConfig.MAX_FILE_SIZE_MB} MB)"
        )


def validate_file_extension(filename: str, allowed_extensions: List[str]) -> None:
    """Validate file extension"""
    ext = os.path.splitext(filename)[1].lower()
    if ext not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"File type '{ext}' not supported. Allowed types: {', '.join(allowed_extensions)}"
        )


def validate_json_payload_size(data: Any) -> None:
    """Validate JSON payload size to prevent memory exhaustion."""
    try:
        json_str = json.dumps(data)
        size = sys.getsizeof(json_str)
        if size > MAX_JSON_PAYLOAD_SIZE:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"JSON payload size {size} bytes exceeds maximum allowed {MAX_JSON_PAYLOAD_SIZE} bytes"
            )
    except (TypeError, ValueError) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid JSON data: {str(e)}"
        )


def create_job_record(
    session: Session,
    user_id: str,
    input_source: InputSource,
    input_data: str,
    brand: Optional[str] = None,
    truncate_large_data: bool = True
) -> Job:
    """Create and save a job record.
    
    Args:
        session: Database session
        user_id: User identifier
        input_source: Source of input data
        input_data: JSON string of input data
        brand: Optional brand identifier
        truncate_large_data: If True, truncate large input_data to summary
        
    Returns:
        Job record
    """
    job_id = f"job-{uuid.uuid4()}"
    
    # FIX #7: Avoid storing huge payloads in database
    # For large batches, store only summary
    stored_data = input_data
    was_truncated = False
    if truncate_large_data and len(input_data) > JOB_DATA_TRUNCATE_BYTES:
        try:
            data = json.loads(input_data)
            summary = {
                "batch_id": data.get("batch_id"),
                "source": data.get("source"),
                "brand": data.get("brand"),
                "total_products": data.get("total_products") or len(data.get("products", [])),
                "truncated": True,
                "original_size": len(input_data),
                "note": "Full data stored in Redis/S3 - see job metadata"
            }
            stored_data = json.dumps(summary)
            was_truncated = True
        except (json.JSONDecodeError, KeyError):
            # If parsing fails, truncate to threshold
            stored_data = input_data[:JOB_DATA_TRUNCATE_BYTES] + "... [TRUNCATED]"
            was_truncated = True
    
    job = Job(
        job_id=job_id,
        status=JobStatus.PENDING,
        input_data=stored_data,
        user_id=user_id,
        data_window_start=datetime.utcnow(),
        data_window_end=datetime.utcnow()
    )
    
    session.add(job)
    session.commit()
    session.refresh(job)
    
    # Store truncation info in metadata for API response warning
    if was_truncated:
        job.metadata = job.metadata or {}
        job.metadata["data_truncated"] = True
        job.metadata["truncation_threshold_kb"] = ModuleAConfig.JOB_DATA_TRUNCATE_KB
        session.commit()
    
    return job


@router.post(
    "/submit/csv", 
    status_code=status.HTTP_202_ACCEPTED,
    responses={
        202: {"description": "File accepted and queued for processing"},
        400: {"description": "Invalid file format or data validation errors"},
        413: {"description": "File size exceeds maximum allowed limit"},
        415: {"description": "Unsupported file type"},
        500: {"description": "Internal server error during processing"}
    }
)
async def submit_csv(
    file: UploadFile = File(..., description="CSV file containing product data"),
    brand: str = Form(..., description="Brand identifier"),
    brand_id: str = Form(None, description="Brand ID (optional)"),
    session: Session = Depends(get_session),
    current_user: str = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Submit product data via CSV file upload.
    
    **CSV Format Requirements:**
    - First row must contain headers
    - Required columns: title, description, category, status, price
    - Optional columns: product_id, brand_id, images, location, contact_email, etc.
    
    **Processing:**
    - File is validated for size and format
    - Data is converted to internal standard schema
    - Validation errors are reported
    - Job is queued for asynchronous processing
    
    **Error Responses:**
    - 400: Invalid CSV format or missing required fields
    - 413: File exceeds 10MB limit
    - 415: File is not a .csv file
    
    **Returns:**
    - 202 Accepted with job_id for status tracking
    """
    # Validate file
    validate_file_extension(file.filename, [".csv"])
    validate_file_size(file)
    
    try:
        # Read CSV content
        content = await file.read()
        csv_data = content.decode('utf-8')
        
        # Validate CSV format
        batch_validator = BatchValidator()
        format_validation = batch_validator.validate_csv(csv_data)
        
        if not format_validation.is_valid:
            logger.warning(
                "CSV validation failed",
                extra={
                    "user_id": current_user,
                    "brand": brand,
                    "errors": format_validation.errors,
                    "warnings": format_validation.warnings
                }
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": "Invalid CSV format",
                    "errors": format_validation.errors,
                    "warnings": format_validation.warnings
                }
            )
        
        # Convert CSV to standard schema
        brand_id_value = brand_id or f"{brand.upper()}-001"
        converter = ConverterFactory.get_converter(InputSource.MANUAL_CSV, brand, brand_id_value)
        products = converter.convert_batch(csv_data)
        
        if not products:
            logger.warning(
                "No valid products found in CSV",
                extra={"user_id": current_user, "brand": brand, "file_size": len(csv_data)}
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No valid products found in CSV file"
            )
        
        logger.info(
            "CSV conversion successful",
            extra={
                "user_id": current_user,
                "brand": brand,
                "product_count": len(products),
                "converter_errors": len(converter.validation_errors)
            }
        )
        
        # Validate batch size
        if len(products) > MAX_BATCH_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Batch size {len(products)} exceeds maximum allowed {MAX_BATCH_SIZE}"
            )
        
        # Create batch object
        batch = ModuleAInputBatch(
            batch_id=f"batch-{uuid.uuid4()}",
            source=InputSource.MANUAL_CSV,
            brand=brand,
            products=products
        )
        
        # Create job record
        job = create_job_record(
            session=session,
            user_id=current_user,
            input_source=InputSource.MANUAL_CSV,
            input_data=batch.model_dump_json(),
            brand=brand
        )
        
        logger.info(
            "CSV job created",
            extra={
                "job_id": job.job_id,
                "user_id": current_user,
                "brand": brand,
                "product_count": len(products),
                "data_truncated": job.metadata.get("data_truncated", False) if job.metadata else False
            }
        )
        
        # Queue Celery task for asynchronous processing
        celery_task = process_products_batch.delay(
            job_id=job.job_id,
            batch_data=batch.model_dump()
        )
        job.celery_task_id = celery_task.id
        session.commit()
        
        return {
            "job_id": job.job_id,
            "status": "queued",
            "products_count": len(products),
            "status_url": f"/api/v1/jobs/{job.job_id}/status",
            "created_at": job.created_at.isoformat()
        }
        
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid CSV encoding. Please use UTF-8 encoding."
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing CSV file: {str(e)}"
        )


@router.post("/submit/xlsx", status_code=status.HTTP_202_ACCEPTED)
async def submit_xlsx(
    file: UploadFile = File(..., description="Excel file containing product data"),
    brand: str = Form(..., description="Brand identifier"),
    brand_id: str = Form(None, description="Brand ID (optional)"),
    session: Session = Depends(get_session),
    current_user: str = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Submit product data via Excel (XLSX) file upload.
    
    **Excel Format Requirements:**
    - First row must contain headers
    - Required columns: title, description, category, status, price
    - Optional columns: product_id, brand_id, images, location, contact_email, etc.
    
    **Processing:**
    - File is validated for size and format
    - Data is converted to internal standard schema
    - Validation errors are reported
    - Job is queued for asynchronous processing
    
    **Returns:**
    - 202 Accepted with job_id for status tracking
    """
    # Validate file
    validate_file_extension(file.filename, [".xlsx"])
    validate_file_size(file)
    
    try:
        # Read Excel content
        content = await file.read()
        
        # Validate Excel format
        batch_validator = BatchValidator()
        format_validation = batch_validator.validate_xlsx(content)
        
        if not format_validation.is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": "Invalid Excel format",
                    "errors": format_validation.errors,
                    "warnings": format_validation.warnings
                }
            )
        
        # Convert Excel to standard schema
        brand_id_value = brand_id or f"{brand.upper()}-001"
        converter = ConverterFactory.get_converter(InputSource.MANUAL_XLSX, brand, brand_id_value)
        products = converter.convert_batch(content)
        
        if not products:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No valid products found in Excel file"
            )
        
        # Validate batch size
        if len(products) > MAX_BATCH_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Batch size {len(products)} exceeds maximum allowed {MAX_BATCH_SIZE}"
            )
        
        # Create batch object
        batch = ModuleAInputBatch(
            batch_id=f"batch-{uuid.uuid4()}",
            source=InputSource.MANUAL_XLSX,
            brand=brand,
            products=products
        )
        
        # Create job record
        job = create_job_record(
            session=session,
            user_id=current_user,
            input_source=InputSource.MANUAL_XLSX,
            input_data=batch.model_dump_json(),
            brand=brand
        )
        
        # Queue Celery task for asynchronous processing
        celery_task = process_products_batch.delay(
            job_id=job.job_id,
            batch_data=batch.model_dump()
        )
        job.celery_task_id = celery_task.id
        session.commit()
        
        return {
            "job_id": job.job_id,
            "status": "queued",
            "products_count": len(products),
            "status_url": f"/api/v1/jobs/{job.job_id}/status",
            "created_at": job.created_at.isoformat()
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing Excel file: {str(e)}"
        )


@router.post("/submit/json", status_code=status.HTTP_202_ACCEPTED)
async def submit_json(
    file: UploadFile = File(..., description="JSON file containing product data"),
    brand: str = Form(..., description="Brand identifier"),
    brand_id: str = Form(None, description="Brand ID (optional)"),
    session: Session = Depends(get_session),
    current_user: str = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Submit product data via JSON file upload.
    
    **JSON Format Requirements:**
    - Valid JSON format (single object or array of objects)
    - Each object must contain: title, description, category, status, price
    - Optional fields: product_id, brand_id, images, location, contact_email, etc.
    
    **Example:**
    ```json
    {
        "title": "Luxury Villa",
        "description": "Beautiful 3-bedroom villa",
        "category": "Real Estate",
        "status": "Available",
        "price": 5000000
    }
    ```
    
    Or array format:
    ```json
    [
        {...},
        {...}
    ]
    ```
    
    **Returns:**
    - 202 Accepted with job_id for status tracking
    """
    # Validate file
    validate_file_extension(file.filename, [".json"])
    validate_file_size(file)
    
    try:
        # Read JSON content
        content = await file.read()
        json_str = content.decode('utf-8')
        
        # Validate JSON format
        batch_validator = BatchValidator()
        format_validation = batch_validator.validate_json_format(json_str)
        
        if not format_validation.is_valid:
            logger.warning(
                "JSON validation failed",
                extra={
                    "user_id": current_user,
                    "brand": brand,
                    "errors": format_validation.errors,
                    "warnings": format_validation.warnings
                }
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": "Invalid JSON format",
                    "errors": format_validation.errors,
                    "warnings": format_validation.warnings
                }
            )
        
        # Convert JSON to standard schema
        brand_id_value = brand_id or f"{brand.upper()}-001"
        converter = ConverterFactory.get_converter(InputSource.MANUAL_JSON, brand, brand_id_value)
        
        # Handle both single object and array
        json_data = json.loads(json_str)
        if isinstance(json_data, dict):
            product = converter.convert(json_data)
            products = [product] if product else []
        elif isinstance(json_data, list):
            products = converter.convert_batch(json_data)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="JSON must be an object or array of objects"
            )
        
        if not products:
            logger.warning(
                "No valid products in JSON",
                extra={"user_id": current_user, "brand": brand}
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No valid products found in JSON file"
            )
        
        # Validate batch size
        if len(products) > MAX_BATCH_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Batch size {len(products)} exceeds maximum allowed {MAX_BATCH_SIZE}"
            )
        
        # Create batch object
        batch = ModuleAInputBatch(
            batch_id=f"batch-{uuid.uuid4()}",
            source=InputSource.MANUAL_JSON,
            brand=brand,
            products=products
        )
        
        # Create job record
        job = create_job_record(
            session=session,
            user_id=current_user,
            input_source=InputSource.MANUAL_JSON,
            input_data=batch.model_dump_json(),
            brand=brand
        )
        
        # Queue Celery task for asynchronous processing
        celery_task = process_products_batch.delay(
            job_id=job.job_id,
            batch_data=batch.model_dump()
        )
        job.celery_task_id = celery_task.id
        session.commit()
        
        return {
            "job_id": job.job_id,
            "status": "queued",
            "products_count": len(products),
            "status_url": f"/api/v1/jobs/{job.job_id}/status",
            "created_at": job.created_at.isoformat()
        }
        
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid JSON format: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing JSON file: {str(e)}"
        )


@router.post("/submit/form", status_code=status.HTTP_202_ACCEPTED)
async def submit_form(
    title: str = Form(..., description="Product title"),
    description: str = Form(..., description="Product description"),
    category: str = Form(..., description="Product category"),
    status_value: str = Form(..., alias="status", description="Product status"),
    price: float = Form(..., description="Product price"),
    brand: str = Form(..., description="Brand identifier"),
    product_id: Optional[str] = Form(None, description="Product ID (auto-generated if not provided)"),
    brand_id: Optional[str] = Form(None, description="Brand ID"),
    currency: Optional[str] = Form(None, description="Price currency (default: INR)"),
    tags: Optional[str] = Form(None, description="Comma-separated tags"),
    images: Optional[str] = Form(None, description="Comma-separated image URLs"),
    contact_email: Optional[str] = Form(None, description="Contact email"),
    contact_phone: Optional[str] = Form(None, description="Contact phone"),
    location_address: Optional[str] = Form(None, description="Location address"),
    location_city: Optional[str] = Form(None, description="City"),
    location_country: Optional[str] = Form(None, description="Country"),
    session: Session = Depends(get_session),
    current_user: str = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Submit a single product via form data.
    
    **Required Fields:**
    - title: Product title (3-200 characters)
    - description: Product description (10-10000 characters)
    - category: Product category
    - status: Product availability status
    - price: Product price (non-negative)
    - brand: Brand identifier
    
    **Optional Fields:**
    - product_id, brand_id, currency, tags, images, contact info, location
    
    **Returns:**
    - 202 Accepted with job_id for status tracking
    """
    try:
        # Build form data dictionary
        form_data = {
            "title": title,
            "description": description,
            "category": category,
            "status": status_value,
            "price": price,
            "brand": brand,
            "product_id": product_id,
            "brand_id": brand_id,
            "currency": currency or ModuleAConfig.DEFAULT_CURRENCY,
            "tags": tags,
            "images": images,
            "contact_email": contact_email,
            "contact_phone": contact_phone,
            "location_address": location_address,
            "location_city": location_city,
            "location_country": location_country or ModuleAConfig.DEFAULT_COUNTRY,
        }
        
        # Remove None values
        form_data = {k: v for k, v in form_data.items() if v is not None}
        
        # Convert form data to standard schema
        brand_id_value = brand_id or f"{brand.upper()}-001"
        converter = ConverterFactory.get_converter(InputSource.MANUAL_FORM, brand, brand_id_value)
        product = converter.convert(form_data)
        
        if not product:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to convert form data to product"
            )
        
        # Validate product
        validator = DataValidator()
        validation_result = validator.validate_product(product)
        
        if not validation_result.is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": "Product validation failed",
                    "errors": validation_result.errors,
                    "warnings": validation_result.warnings
                }
            )
        
        # Create batch with single product
        batch = ModuleAInputBatch(
            batch_id=f"batch-{uuid.uuid4()}",
            source=InputSource.MANUAL_FORM,
            brand=brand,
            products=[product]
        )
        
        # Create job record
        job = create_job_record(
            session=session,
            user_id=current_user,
            input_source=InputSource.MANUAL_FORM,
            input_data=batch.model_dump_json(),
            brand=brand
        )
        
        # Queue Celery task for processing
        celery_task = process_products_batch.delay(
            job_id=job.job_id,
            batch_data=batch.model_dump()
        )
        job.celery_task_id = celery_task.id
        session.commit()
        
        return {
            "job_id": job.job_id,
            "status": "queued",
            "product_id": product.product_id,
            "status_url": f"/api/v1/jobs/{job.job_id}/status",
            "created_at": job.created_at.isoformat()
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing form data: {str(e)}"
        )


@router.post("/submit/api", status_code=status.HTTP_202_ACCEPTED)
async def submit_api_data(
    data: Dict[str, Any],
    brand: str,
    source_api: str = "MOD1000",
    session: Session = Depends(get_session),
    current_user: str = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Submit product data from external API (e.g., MOD1000).
    
    **Request Body:**
    - data: Product data in external API format
    - brand: Brand identifier
    - source_api: API source identifier (default: MOD1000)
    
    **Supported APIs:**
    - MOD1000: Real estate/property data
    - Partner APIs: Custom partner integrations
    
    **Returns:**
    - 202 Accepted with job_id for status tracking
    """
    try:
        # Determine input source
        if source_api.upper() == "MOD1000":
            input_source = InputSource.API_MOD1000
        else:
            input_source = InputSource.API_PARTNER
        
        # Convert API data to standard schema
        brand_id_value = f"{brand.upper()}-001"  # Default for API sources
        converter = ConverterFactory.get_converter(input_source, brand, brand_id_value)
        
        # Handle single object or array
        if isinstance(data, dict):
            product = converter.convert(data)
            products = [product] if product else []
        elif isinstance(data, list):
            products = converter.convert_batch(data)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Data must be an object or array of objects"
            )
        
        if not products:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No valid products found in API data"
            )
        
        # Validate batch size
        if len(products) > MAX_BATCH_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Batch size {len(products)} exceeds maximum allowed {MAX_BATCH_SIZE}"
            )
        
        # Create batch object
        batch = ModuleAInputBatch(
            batch_id=f"batch-{uuid.uuid4()}",
            source=input_source,
            brand=brand,
            products=products
        )
        
        # Create job record
        job = create_job_record(
            session=session,
            user_id=current_user,
            input_source=input_source,
            input_data=batch.model_dump_json(),
            brand=brand
        )
        
        # Queue Celery task for processing
        celery_task = process_products_batch.delay(
            job_id=job.job_id,
            batch_data=batch.model_dump()
        )
        job.celery_task_id = celery_task.id
        session.commit()
        
        return {
            "job_id": job.job_id,
            "status": "queued",
            "products_count": len(products),
            "source_api": source_api,
            "status_url": f"/api/v1/jobs/{job.job_id}/status",
            "created_at": job.created_at.isoformat()
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing API data: {str(e)}"
        )


@router.post("/batch", status_code=status.HTTP_202_ACCEPTED)
async def submit_batch(
    batch: ModuleAInputBatch,
    session: Session = Depends(get_session),
    current_user: str = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Submit a pre-validated batch of products.
    
    **Use Case:**
    - For clients who have already converted their data to ModuleAStandardProduct format
    - Bypasses conversion step but still validates data
    
    **Request Body:**
    - ModuleAInputBatch object with products array
    
    **Returns:**
    - 202 Accepted with job_id for status tracking
    """
    try:
        # FIX #5: Validate payload size to prevent memory exhaustion
        validate_json_payload_size(batch.model_dump())
        
        # Validate batch size
        if len(batch.products) > MAX_BATCH_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Batch size {len(batch.products)} exceeds maximum allowed {MAX_BATCH_SIZE}"
            )
        
        if not batch.products:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Batch must contain at least one product"
            )
        
        # Validate all products
        validator = DataValidator()
        validation_errors = []
        
        for idx, product in enumerate(batch.products):
            validation_result = validator.validate_product(product)
            if not validation_result.is_valid:
                validation_errors.append({
                    "product_index": idx,
                    "product_id": product.product_id,
                    "errors": validation_result.errors
                })
        
        if validation_errors:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": "Batch validation failed",
                    "validation_errors": validation_errors
                }
            )
        
        # Create job record
        job = create_job_record(
            session=session,
            user_id=current_user,
            input_source=batch.source,
            input_data=batch.model_dump_json(),
            brand=batch.brand
        )
        
        # Queue Celery task for asynchronous processing
        celery_task = process_products_batch.delay(
            job_id=job.job_id,
            batch_data=batch.model_dump()
        )
        job.celery_task_id = celery_task.id
        session.commit()
        
        # ...existing code...
        session.commit()
        
        return {
            "job_id": job.job_id,
            "status": "queued",
            "products_count": len(batch.products),
            "status_url": f"/api/v1/jobs/{job.job_id}/status",
            "created_at": job.created_at.isoformat()
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing batch: {str(e)}"
        )


@router.get("/validate/csv")
async def validate_csv_format(
    file: UploadFile = File(..., description="CSV file to validate"),
    current_user: str = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Validate CSV file format without submitting for processing.
    
    **Use Case:**
    - Check if CSV file is properly formatted before submission
    - Get validation feedback to fix issues
    
    **Returns:**
    - Validation result with errors and warnings
    """
    validate_file_extension(file.filename, [".csv"])
    validate_file_size(file)
    
    try:
        content = await file.read()
        csv_data = content.decode('utf-8')
        
        batch_validator = BatchValidator()
        validation_result = batch_validator.validate_csv(csv_data)
        
        return {
            "is_valid": validation_result.is_valid,
            "errors": validation_result.errors,
            "warnings": validation_result.warnings,
            "filename": file.filename
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error validating CSV: {str(e)}"
        )


@router.get("/health")
async def products_health_check() -> Dict[str, Any]:
    """Health check for products API"""
    return {
        "status": "healthy",
        "service": "products-api",
        "max_file_size_mb": ModuleAConfig.MAX_FILE_SIZE_MB,
        "max_batch_size": ModuleAConfig.MAX_BATCH_SIZE,
        "allowed_upload_types": ALLOWED_UPLOAD_EXTENSIONS
    }

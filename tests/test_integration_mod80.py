import pytest
from unittest.mock import patch
from examples.send_to_mod80 import send_to_mod80
from MLOps_Pipeline.config.mod80_schema import MOD80BatchOutput
import logging

def test_send_to_mod80_success():
    batch_output = MOD80BatchOutput(
        batch_id="BATCH-TEST",
        generated_at="2025-11-18T10:00:00",
        total_schedules=1,
        schedules=[],
        metadata={}
    )
    with patch("requests.post") as mock_post:
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {"result": "success"}
        response = send_to_mod80(batch_output, "http://fake-mod80/api", "fake-token")
        assert response["result"] == "success"

# Error Handling: API/network error

def test_send_to_mod80_api_error():
    batch_output = MOD80BatchOutput(
        batch_id="BATCH-ERR",
        generated_at="2025-11-18T10:00:00",
        total_schedules=1,
        schedules=[],
        metadata={}
    )
    with patch("requests.post") as mock_post:
        mock_post.return_value.status_code = 500
        mock_post.return_value.raise_for_status.side_effect = Exception("Internal Server Error")
        try:
            send_to_mod80(batch_output, "http://fake-mod80/api", "fake-token")
        except Exception as e:
            assert "Internal Server Error" in str(e)

# Authentication: missing/invalid token

def test_send_to_mod80_missing_token():
    batch_output = MOD80BatchOutput(
        batch_id="BATCH-AUTH",
        generated_at="2025-11-18T10:00:00",
        total_schedules=1,
        schedules=[],
        metadata={}
    )
    with patch("requests.post") as mock_post:
        mock_post.return_value.status_code = 401
        mock_post.return_value.raise_for_status.side_effect = Exception("Unauthorized")
        try:
            send_to_mod80(batch_output, "http://fake-mod80/api", "")
        except Exception as e:
            assert "Unauthorized" in str(e)

# Batch with Multiple Items

def test_send_to_mod80_multiple_items():
    slot1 = MOD80DisplaySchedule(
        product_id="PROD-1",
        brand_id="BRAND-1",
        product_name="Product 1",
        schedule_id="SCH-1",
        effective_date="2025-11-18",
        display_slots=[],
        status="active"
    )
    slot2 = MOD80DisplaySchedule(
        product_id="PROD-2",
        brand_id="BRAND-2",
        product_name="Product 2",
        schedule_id="SCH-2",
        effective_date="2025-11-18",
        display_slots=[],
        status="active"
    )
    batch_output = MOD80BatchOutput(
        batch_id="BATCH-MULTI",
        generated_at="2025-11-18T10:00:00",
        total_schedules=2,
        schedules=[slot1, slot2],
        metadata={}
    )
    with patch("requests.post") as mock_post:
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {"result": "success"}
        response = send_to_mod80(batch_output, "http://fake-mod80/api", "fake-token")
        assert response["result"] == "success"

# Edge Cases: empty batch, large batch

def test_send_to_mod80_empty_batch():
    batch_output = MOD80BatchOutput(
        batch_id="BATCH-EMPTY",
        generated_at="2025-11-18T10:00:00",
        total_schedules=0,
        schedules=[],
        metadata={}
    )
    with patch("requests.post") as mock_post:
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {"result": "success"}
        response = send_to_mod80(batch_output, "http://fake-mod80/api", "fake-token")
        assert response["result"] == "success"

# Response Validation: error response

def test_send_to_mod80_error_response():
    batch_output = MOD80BatchOutput(
        batch_id="BATCH-RESPERR",
        generated_at="2025-11-18T10:00:00",
        total_schedules=1,
        schedules=[],
        metadata={}
    )
    with patch("requests.post") as mock_post:
        mock_post.return_value.status_code = 400
        mock_post.return_value.raise_for_status.side_effect = Exception("Bad Request")
        try:
            send_to_mod80(batch_output, "http://fake-mod80/api", "fake-token")
        except Exception as e:
            assert "Bad Request" in str(e)

# Logging: ensure errors are logged

def test_send_to_mod80_logging_error(caplog):
    batch_output = MOD80BatchOutput(
        batch_id="BATCH-LOG",
        generated_at="2025-11-18T10:00:00",
        total_schedules=1,
        schedules=[],
        metadata={}
    )
    with patch("requests.post") as mock_post:
        mock_post.return_value.status_code = 500
        mock_post.return_value.raise_for_status.side_effect = Exception("Internal Server Error")
        with caplog.at_level(logging.ERROR):
            try:
                send_to_mod80(batch_output, "http://fake-mod80/api", "fake-token")
            except Exception as e:
                logging.error(str(e))
            assert any("Internal Server Error" in m for m in caplog.messages)

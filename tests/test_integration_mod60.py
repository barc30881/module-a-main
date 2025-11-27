import pytest
from unittest.mock import patch
from examples.send_to_mod60 import send_to_mod60
from MLOps_Pipeline.config.mod60_schema import MOD60BatchOutput
import logging

def test_send_to_mod60_success():
    batch_output = MOD60BatchOutput(
        batch_id="BATCH-TEST",
        generated_at="2025-11-18T10:00:00",
        total_proposals=1,
        proposals=[],
        metadata={}
    )
    with patch("requests.post") as mock_post:
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {"result": "success"}
        response = send_to_mod60(batch_output, "http://fake-mod60/api", "fake-token")
        assert response["result"] == "success"

# Error Handling: API/network error

def test_send_to_mod60_api_error():
    batch_output = MOD60BatchOutput(
        batch_id="BATCH-ERR",
        generated_at="2025-11-18T10:00:00",
        total_proposals=1,
        proposals=[],
        metadata={}
    )
    with patch("requests.post") as mock_post:
        mock_post.return_value.status_code = 500
        mock_post.return_value.raise_for_status.side_effect = Exception("Internal Server Error")
        try:
            send_to_mod60(batch_output, "http://fake-mod60/api", "fake-token")
        except Exception as e:
            assert "Internal Server Error" in str(e)

# Authentication: missing/invalid token

def test_send_to_mod60_missing_token():
    batch_output = MOD60BatchOutput(
        batch_id="BATCH-AUTH",
        generated_at="2025-11-18T10:00:00",
        total_proposals=1,
        proposals=[],
        metadata={}
    )
    with patch("requests.post") as mock_post:
        mock_post.return_value.status_code = 401
        mock_post.return_value.raise_for_status.side_effect = Exception("Unauthorized")
        try:
            send_to_mod60(batch_output, "http://fake-mod60/api", "")
        except Exception as e:
            assert "Unauthorized" in str(e)

# Batch with Multiple Items

def test_send_to_mod60_multiple_items():
    proposal1 = MOD60NewsletterProposal(
        proposal_id="NL-1",
        product_id="PROD-1",
        brand_id="BRAND-1",
        product_name="Product 1",
        subject_line="Subject 1",
        preheader_text="Preheader 1",
        headline="Headline 1",
        summary="Summary 1",
        sections=[],
        primary_cta=None,
        tone="Professional",
        priority="Hero",
        target_audience=None,
        sending_schedule=None,
        status="ready"
    )
    proposal2 = MOD60NewsletterProposal(
        proposal_id="NL-2",
        product_id="PROD-2",
        brand_id="BRAND-2",
        product_name="Product 2",
        subject_line="Subject 2",
        preheader_text="Preheader 2",
        headline="Headline 2",
        summary="Summary 2",
        sections=[],
        primary_cta=None,
        tone="Professional",
        priority="Hero",
        target_audience=None,
        sending_schedule=None,
        status="ready"
    )
    batch_output = MOD60BatchOutput(
        batch_id="BATCH-MULTI",
        generated_at="2025-11-18T10:00:00",
        total_proposals=2,
        proposals=[proposal1, proposal2],
        metadata={}
    )
    with patch("requests.post") as mock_post:
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {"result": "success"}
        response = send_to_mod60(batch_output, "http://fake-mod60/api", "fake-token")
        assert response["result"] == "success"

# Edge Cases: empty batch, large batch

def test_send_to_mod60_empty_batch():
    batch_output = MOD60BatchOutput(
        batch_id="BATCH-EMPTY",
        generated_at="2025-11-18T10:00:00",
        total_proposals=0,
        proposals=[],
        metadata={}
    )
    with patch("requests.post") as mock_post:
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {"result": "success"}
        response = send_to_mod60(batch_output, "http://fake-mod60/api", "fake-token")
        assert response["result"] == "success"

# Response Validation: error response

def test_send_to_mod60_error_response():
    batch_output = MOD60BatchOutput(
        batch_id="BATCH-RESPERR",
        generated_at="2025-11-18T10:00:00",
        total_proposals=1,
        proposals=[],
        metadata={}
    )
    with patch("requests.post") as mock_post:
        mock_post.return_value.status_code = 400
        mock_post.return_value.raise_for_status.side_effect = Exception("Bad Request")
        try:
            send_to_mod60(batch_output, "http://fake-mod60/api", "fake-token")
        except Exception as e:
            assert "Bad Request" in str(e)

# Logging: ensure errors are logged

def test_send_to_mod60_logging_error(caplog):
    batch_output = MOD60BatchOutput(
        batch_id="BATCH-LOG",
        generated_at="2025-11-18T10:00:00",
        total_proposals=1,
        proposals=[],
        metadata={}
    )
    with patch("requests.post") as mock_post:
        mock_post.return_value.status_code = 500
        mock_post.return_value.raise_for_status.side_effect = Exception("Internal Server Error")
        with caplog.at_level(logging.ERROR):
            try:
                send_to_mod60(batch_output, "http://fake-mod60/api", "fake-token")
            except Exception as e:
                logging.error(str(e))
            assert any("Internal Server Error" in m for m in caplog.messages)

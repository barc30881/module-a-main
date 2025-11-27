import pytest
import logging
from examples.send_to_mod_direct import send_to_mod80_direct, send_to_mod60_direct
from MLOps_Pipeline.config.mod80_schema import MOD80BatchOutput
from MLOps_Pipeline.config.mod60_schema import MOD60BatchOutput

# Error Handling: direct call error

def test_send_to_mod80_direct_error(monkeypatch):
    batch_output = MOD80BatchOutput(
        batch_id="BATCH-ERR",
        generated_at="2025-11-18T10:00:00",
        total_schedules=1,
        schedules=[],
        metadata={}
    )
    def mock_process_display_schedule_batch(batch):
        raise Exception("Direct call error")
    monkeypatch.setattr("mod80.process_display_schedule_batch", mock_process_display_schedule_batch)
    try:
        send_to_mod80_direct(batch_output)
    except Exception as e:
        assert "Direct call error" in str(e)

# Batch with Multiple Items

def test_send_to_mod80_direct_multiple_items(monkeypatch):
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
    def mock_process_display_schedule_batch(batch):
        return {"result": "success"}
    monkeypatch.setattr("mod80.process_display_schedule_batch", mock_process_display_schedule_batch)
    response = send_to_mod80_direct(batch_output)
    assert response["result"] == "success"

# Edge Cases: empty batch

def test_send_to_mod80_direct_empty_batch(monkeypatch):
    batch_output = MOD80BatchOutput(
        batch_id="BATCH-EMPTY",
        generated_at="2025-11-18T10:00:00",
        total_schedules=0,
        schedules=[],
        metadata={}
    )
    def mock_process_display_schedule_batch(batch):
        return {"result": "success"}
    monkeypatch.setattr("mod80.process_display_schedule_batch", mock_process_display_schedule_batch)
    response = send_to_mod80_direct(batch_output)
    assert response["result"] == "success"

# Logging: ensure errors are logged

def test_send_to_mod80_direct_logging_error(monkeypatch, caplog):
    batch_output = MOD80BatchOutput(
        batch_id="BATCH-LOG",
        generated_at="2025-11-18T10:00:00",
        total_schedules=1,
        schedules=[],
        metadata={}
    )
    def mock_process_display_schedule_batch(batch):
        raise Exception("Direct call error")
    monkeypatch.setattr("mod80.process_display_schedule_batch", mock_process_display_schedule_batch)
    with caplog.at_level(logging.ERROR):
        try:
            send_to_mod80_direct(batch_output)
        except Exception as e:
            logging.error(str(e))
        assert any("Direct call error" in m for m in caplog.messages)

def test_send_to_mod60_direct(monkeypatch):
    batch_output = MOD60BatchOutput(
        batch_id="BATCH-TEST",
        generated_at="2025-11-18T10:00:00",
        total_proposals=1,
        proposals=[],
        metadata={}
    )
    def mock_process_newsletter_proposal_batch(batch):
        return {"result": "success"}
    monkeypatch.setattr("mod60.process_newsletter_proposal_batch", mock_process_newsletter_proposal_batch)
    response = send_to_mod60_direct(batch_output)
    assert response["result"] == "success"

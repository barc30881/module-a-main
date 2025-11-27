"""
Test examples for MOD80 and MOD60 output schemas with brand_id usage
"""
import pytest
from MLOps_Pipeline.config.mod80_schema import MOD80DisplaySchedule, DisplaySlot, DayOfWeek, ChannelType, PriorityLevel, RecurrenceType, MOD80BatchOutput
from MLOps_Pipeline.config.mod60_schema import MOD60NewsletterProposal, ContentSection, ContentType, CTAType, ContentPriority, ToneStyle, CallToAction, SendingSchedule, TargetAudienceNewsletter, MOD60BatchOutput
from datetime import datetime, date

# MOD80 Example

def test_mod80_display_schedule_with_brand_id():
    slot = DisplaySlot(
        day_of_week=DayOfWeek.MONDAY,
        time_slot="09:00",
        duration_minutes=60,
        channel=ChannelType.WEBSITE,
        priority=PriorityLevel.HIGH,
        position=1
    )
    schedule = MOD80DisplaySchedule(
        product_id="PROD-123",
        brand_id="BRAND-001",
        product_name="Test Product",
        schedule_id="SCH-001",
        effective_date=date.today().isoformat(),
        display_slots=[slot],
        recurrence=None,
        target_audience=None,
        status="active"
    )
    assert schedule.brand_id == "BRAND-001"
    assert schedule.product_id == "PROD-123"
    assert schedule.display_slots[0].channel == ChannelType.WEBSITE

# MOD60 Example

def test_mod60_newsletter_proposal_with_brand_id():
    section = ContentSection(
        section_id="SEC-001",
        section_title="Main Feature",
        content_type=ContentType.PRODUCT_SHOWCASE,
        body_text="Showcasing our latest product.",
        images=[],
        cta=None
    )
    cta = CallToAction(
        type=CTAType.VIEW_DETAILS,
        text="View Details",
        url="https://example.com/product"
    )
    sending = SendingSchedule(
        recommended_send_date=date.today().isoformat(),
        recommended_send_time="10:00",
        timezone="UTC",
        send_rationale="Best engagement time"
    )
    proposal = MOD60NewsletterProposal(
        proposal_id="NL-001",
        product_id="PROD-123",
        brand_id="BRAND-001",
        product_name="Test Product",
        subject_line="Introducing Test Product!",
        preheader_text="Don't miss out.",
        headline="Test Product Launch",
        summary="A brief intro to our new product.",
        sections=[section],
        primary_cta=cta,
        tone=ToneStyle.PROFESSIONAL,
        priority=ContentPriority.HERO,
        target_audience=TargetAudienceNewsletter(segments=[]),
        sending_schedule=sending,
        status="ready"
    )
    assert proposal.brand_id == "BRAND-001"
    assert proposal.product_id == "PROD-123"
    assert proposal.primary_cta.type == CTAType.VIEW_DETAILS

# Batch Output Creation

def test_mod80_batch_output():
    slot = DisplaySlot(
        day_of_week=DayOfWeek.FRIDAY,
        time_slot="15:00",
        duration_minutes=30,
        channel=ChannelType.EMAIL,
        priority=PriorityLevel.MEDIUM,
        position=2
    )
    schedule = MOD80DisplaySchedule(
        product_id="PROD-456",
        brand_id="BRAND-002",
        product_name="Another Product",
        schedule_id="SCH-002",
        effective_date="2025-12-01",
        display_slots=[slot],
        recurrence=None,
        target_audience=None,
        status="active"
    )
    batch = MOD80BatchOutput(
        batch_id="BATCH-001",
        generated_at=datetime.now().isoformat(),
        total_schedules=1,
        schedules=[schedule],
        metadata={"source": "test"}
    )
    assert batch.total_schedules == 1
    assert batch.schedules[0].brand_id == "BRAND-002"

def test_mod60_batch_output():
    section = ContentSection(
        section_id="SEC-002",
        section_title="Promo",
        content_type=ContentType.PROMOTIONAL_OFFER,
        body_text="Special offer!",
        images=[],
        cta=None
    )
    cta = CallToAction(
        type=CTAType.BOOK_NOW,
        text="Book Now",
        url="https://example.com/book"
    )
    sending = SendingSchedule(
        recommended_send_date="2025-12-01",
        recommended_send_time="12:00",
        timezone="UTC",
        send_rationale="Lunch hour"
    )
    proposal = MOD60NewsletterProposal(
        proposal_id="NL-002",
        product_id="PROD-456",
        brand_id="BRAND-002",
        product_name="Another Product",
        subject_line="Special Offer!",
        preheader_text="Limited time only.",
        headline="Promo Headline",
        summary="Get it now!",
        sections=[section],
        primary_cta=cta,
        tone=ToneStyle.URGENT,
        priority=ContentPriority.PRIMARY,
        target_audience=TargetAudienceNewsletter(segments=[]),
        sending_schedule=sending,
        status="ready"
    )
    batch = MOD60BatchOutput(
        batch_id="BATCH-002",
        generated_at=datetime.now().isoformat(),
        total_proposals=1,
        proposals=[proposal],
        metadata={"source": "test"}
    )
    assert batch.total_proposals == 1
    assert batch.proposals[0].brand_id == "BRAND-002"

# Validation Errors

def test_mod80_missing_brand_id_raises():
    slot = DisplaySlot(
        day_of_week=DayOfWeek.SATURDAY,
        time_slot="18:00",
        duration_minutes=45,
        channel=ChannelType.NEWSLETTER,
        priority=PriorityLevel.LOW,
        position=3
    )
    with pytest.raises(Exception):
        MOD80DisplaySchedule(
            product_id="PROD-789",
            product_name="Missing Brand",
            schedule_id="SCH-003",
            effective_date="2025-12-02",
            display_slots=[slot],
            recurrence=None,
            target_audience=None,
            status="active"
        )

def test_mod60_invalid_enum_raises():
    section = ContentSection(
        section_id="SEC-003",
        section_title="Invalid Enum",
        content_type="NotAType",
        body_text="Invalid enum value.",
        images=[],
        cta=None
    )
    cta = CallToAction(
        type="NotAType",
        text="Invalid CTA",
        url="https://example.com/invalid"
    )
    sending = SendingSchedule(
        recommended_send_date="2025-12-03",
        recommended_send_time="14:00",
        timezone="UTC",
        send_rationale="Afternoon"
    )
    with pytest.raises(Exception):
        MOD60NewsletterProposal(
            proposal_id="NL-003",
            product_id="PROD-789",
            brand_id="BRAND-003",
            product_name="Invalid Enum",
            subject_line="Invalid Enum!",
            preheader_text="Error expected.",
            headline="Invalid Headline",
            summary="Should fail.",
            sections=[section],
            primary_cta=cta,
            tone="NotATone",
            priority="NotAPriority",
            target_audience=TargetAudienceNewsletter(segments=[]),
            sending_schedule=sending,
            status="ready"
        )

# Optional Fields

def test_mod80_optional_fields():
    slot = DisplaySlot(
        day_of_week=DayOfWeek.SUNDAY,
        time_slot="20:00",
        duration_minutes=90,
        channel=ChannelType.PARTNER_SITE,
        priority=PriorityLevel.CRITICAL,
        position=4
    )
    schedule = MOD80DisplaySchedule(
        product_id="PROD-999",
        brand_id="BRAND-999",
        product_name="Optional Fields",
        schedule_id="SCH-999",
        effective_date="2025-12-04",
        display_slots=[slot],
        status="draft"
    )
    assert schedule.status == "draft"

def test_mod60_optional_fields():
    section = ContentSection(
        section_id="SEC-999",
        section_title="Optional",
        content_type=ContentType.INDUSTRY_NEWS,
        body_text="Optional fields test.",
        images=[],
        cta=None
    )
    cta = CallToAction(
        type=CTAType.LEARN_MORE,
        text="Learn More",
        url="https://example.com/learn"
    )
    sending = SendingSchedule(
        recommended_send_date="2025-12-05",
        recommended_send_time="16:00",
        timezone="UTC",
        send_rationale="Evening"
    )
    proposal = MOD60NewsletterProposal(
        proposal_id="NL-999",
        product_id="PROD-999",
        brand_id="BRAND-999",
        product_name="Optional Fields",
        subject_line="Optional Fields Test",
        preheader_text="Testing optional fields.",
        headline="Optional Headline",
        summary="Optional summary.",
        sections=[section],
        primary_cta=cta,
        tone=ToneStyle.INFORMATIVE,
        priority=ContentPriority.SECONDARY,
        target_audience=TargetAudienceNewsletter(segments=[]),
        sending_schedule=sending,
        status="archived"
    )
    assert proposal.status == "archived"

# Edge Cases

def test_mod80_edge_cases():
    slot = DisplaySlot(
        day_of_week=DayOfWeek.MONDAY,
        time_slot="00:00",
        duration_minutes=5,
        channel=ChannelType.WEBSITE,
        priority=PriorityLevel.LOW,
        position=0
    )
    schedule = MOD80DisplaySchedule(
        product_id="PROD-EDGE",
        brand_id="BRAND-EDGE",
        product_name="Edge Case",
        schedule_id="SCH-EDGE",
        effective_date="2025-01-01",
        display_slots=[slot],
        status="completed"
    )
    assert schedule.display_slots[0].duration_minutes == 5

def test_mod60_edge_cases():
    section = ContentSection(
        section_id="SEC-EDGE",
        section_title="Edge",
        content_type=ContentType.BRAND_STORY,
        body_text="Edge case test.",
        images=[],
        cta=None
    )
    cta = CallToAction(
        type=CTAType.SCHEDULE_VISIT,
        text="Schedule Visit",
        url="https://example.com/visit"
    )
    sending = SendingSchedule(
        recommended_send_date="2025-01-01",
        recommended_send_time="00:00",
        timezone="UTC",
        send_rationale="Midnight"
    )
    proposal = MOD60NewsletterProposal(
        proposal_id="NL-EDGE",
        product_id="PROD-EDGE",
        brand_id="BRAND-EDGE",
        product_name="Edge Case",
        subject_line="Edge Case Test",
        preheader_text="Edge case preheader.",
        headline="Edge Headline",
        summary="Edge summary.",
        sections=[section],
        primary_cta=cta,
        tone=ToneStyle.FRIENDLY,
        priority=ContentPriority.TERTIARY,
        target_audience=TargetAudienceNewsletter(segments=[]),
        sending_schedule=sending,
        status="sent"
    )
    assert proposal.priority == ContentPriority.TERTIARY

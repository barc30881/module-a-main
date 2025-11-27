"""
Tests for database models
"""
import pytest
import os

# Disable Secret Manager before importing any modules
os.environ["USE_SECRET_MANAGER"] = "false"

from datetime import datetime, timezone
from sqlmodel import Session, create_engine, SQLModel
from app.models.job import Job, JobStatus
from app.core.config import Settings


@pytest.fixture
def in_memory_db():
    """Create an in-memory SQLite database for testing"""
    engine = create_engine("sqlite:///:memory:")
    SQLModel.metadata.create_all(engine)
    return engine


@pytest.fixture
def db_session(in_memory_db):
    """Create a database session for testing"""
    with Session(in_memory_db) as session:
        yield session


class TestJobStatus:
    """Test JobStatus enum"""
    
    def test_job_status_values(self):
        """Test all JobStatus enum values"""
        assert JobStatus.PENDING == "pending"
        assert JobStatus.PROCESSING == "processing"
        assert JobStatus.COMPLETED == "completed"
        assert JobStatus.FAILED == "failed"
    
    def test_job_status_enum_members(self):
        """Test JobStatus has all expected members"""
        expected_statuses = {"PENDING", "PROCESSING", "COMPLETED", "FAILED"}
        actual_statuses = {status.name for status in JobStatus}
        assert actual_statuses == expected_statuses


class TestJobModel:
    """Test Job model"""
    
    def test_create_job(self, db_session):
        """Test creating a job"""
        job = Job(
            job_id="test-job-1",
            input_data='{"test": "data"}',
            feature_set_hash="abc123",
            user_id="user1"
        )
        db_session.add(job)
        db_session.commit()
        db_session.refresh(job)
        
        assert job.job_id == "test-job-1"
        assert job.status == JobStatus.PENDING
        assert job.input_data == '{"test": "data"}'
        assert job.result_data is None
        assert job.error_message is None
        assert job.feature_set_hash == "abc123"
        assert job.user_id == "user1"
        assert job.created_at is not None
        assert job.updated_at is not None
        assert job.completed_at is None
    
    def test_job_default_status(self, db_session):
        """Test job defaults to PENDING status"""
        job = Job(job_id="test-job-2", input_data='{"test": "data"}')
        assert job.status == JobStatus.PENDING
    
    def test_mark_processing(self, db_session):
        """Test mark_processing method"""
        job = Job(job_id="test-job-3", input_data='{"test": "data"}')
        db_session.add(job)
        db_session.commit()
        
        # SQLite stores naive timestamps, so compare as naive
        original_updated_at = job.updated_at.replace(tzinfo=None) if job.updated_at.tzinfo else job.updated_at
        job.mark_processing()
        new_updated_at = job.updated_at.replace(tzinfo=None) if job.updated_at.tzinfo else job.updated_at
        
        assert job.status == JobStatus.PROCESSING
        assert new_updated_at >= original_updated_at
    
    def test_mark_completed(self, db_session):
        """Test mark_completed method"""
        job = Job(job_id="test-job-4", input_data='{"test": "data"}')
        job.status = JobStatus.PROCESSING
        db_session.add(job)
        db_session.commit()
        
        result = '{"recommendations": ["test"]}'
        job.mark_completed(result)
        
        assert job.status == JobStatus.COMPLETED
        assert job.result_data == result
        assert job.completed_at is not None
        assert job.error_message is None
    
    def test_mark_failed(self, db_session):
        """Test mark_failed method"""
        job = Job(job_id="test-job-5", input_data='{"test": "data"}')
        job.status = JobStatus.PROCESSING
        db_session.add(job)
        db_session.commit()
        
        error_msg = "Test error message"
        job.mark_failed(error_msg)
        
        assert job.status == JobStatus.FAILED
        assert job.error_message == error_msg
        assert job.completed_at is not None
    
    def test_job_with_timestamps(self, db_session):
        """Test job timestamps are set correctly"""
        job = Job(job_id="test-job-6", input_data='{"test": "data"}')
        db_session.add(job)
        db_session.commit()
        db_session.refresh(job)
        
        # Verify timestamps exist and are datetime objects
        assert job.created_at is not None
        assert job.updated_at is not None
        assert isinstance(job.created_at, datetime)
        assert isinstance(job.updated_at, datetime)
    
    def test_job_with_optional_fields(self, db_session):
        """Test job with all optional fields"""
        job = Job(
            job_id="test-job-7",
            input_data='{"test": "data"}',
            result_data='{"output": "test"}',
            error_message="test error",
            feature_set_hash="hash123",
            data_window_start=datetime.now(timezone.utc),
            data_window_end=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc),
            user_id="user123"
        )
        db_session.add(job)
        db_session.commit()
        db_session.refresh(job)
        
        assert job.result_data == '{"output": "test"}'
        assert job.error_message == "test error"
        assert job.feature_set_hash == "hash123"
        assert job.data_window_start is not None
        assert job.data_window_end is not None
        assert job.completed_at is not None
        assert job.user_id == "user123"
    
    def test_query_by_status(self, db_session):
        """Test querying jobs by status"""
        job1 = Job(job_id="job-1", input_data='{"test": "data"}', status=JobStatus.PENDING)
        job2 = Job(job_id="job-2", input_data='{"test": "data"}', status=JobStatus.COMPLETED)
        job3 = Job(job_id="job-3", input_data='{"test": "data"}', status=JobStatus.PENDING)
        
        db_session.add_all([job1, job2, job3])
        db_session.commit()
        
        from sqlmodel import select
        statement = select(Job).where(Job.status == JobStatus.PENDING)
        pending_jobs = db_session.exec(statement).all()
        assert len(pending_jobs) == 2
        assert all(job.status == JobStatus.PENDING for job in pending_jobs)
    
    def test_query_by_user_and_status(self, db_session):
        """Test querying jobs by user_id and status (composite index)"""
        job1 = Job(job_id="job-1", input_data='{"test": "data"}', user_id="user1", status=JobStatus.PENDING)
        job2 = Job(job_id="job-2", input_data='{"test": "data"}', user_id="user1", status=JobStatus.COMPLETED)
        job3 = Job(job_id="job-3", input_data='{"test": "data"}', user_id="user2", status=JobStatus.PENDING)
        
        db_session.add_all([job1, job2, job3])
        db_session.commit()
        
        from sqlmodel import select
        statement = select(Job).where(
            Job.user_id == "user1",
            Job.status == JobStatus.PENDING
        )
        user1_pending = db_session.exec(statement).all()
        
        assert len(user1_pending) == 1
        assert user1_pending[0].job_id == "job-1"


class TestDatabaseConfig:
    """Test database configuration"""
    
    def test_database_url_construction(self):
        """Test DATABASE_URL is constructed correctly"""
        # Disable secret manager for testing
        os.environ["USE_SECRET_MANAGER"] = "false"
        os.environ["DB_USER"] = "testuser"
        os.environ["DB_PASSWORD"] = "testpass"
        os.environ["DB_HOST"] = "testhost"
        os.environ["DB_PORT"] = "5433"
        os.environ["DB_NAME"] = "testdb"
        
        settings = Settings()
        expected_url = "postgresql://testuser:testpass@testhost:5433/testdb"
        assert settings.DATABASE_URL == expected_url
    
    def test_database_url_default_values(self):
        """Test DATABASE_URL with default values"""
        # Clear environment variables
        for key in ["DB_USER", "DB_PASSWORD", "DB_HOST", "DB_PORT", "DB_NAME"]:
            os.environ.pop(key, None)
        
        os.environ["USE_SECRET_MANAGER"] = "false"
        os.environ["DB_PASSWORD"] = "testpass"
        
        settings = Settings()
        # Should use defaults from Settings class
        assert "postgresql://" in settings.DATABASE_URL
        assert "localhost" in settings.DATABASE_URL
        assert "5432" in settings.DATABASE_URL
    
    def test_db_password_from_env(self):
        """Test DB_PASSWORD is read from environment"""
        os.environ["USE_SECRET_MANAGER"] = "false"
        os.environ["DB_PASSWORD"] = "secret_password"
        
        settings = Settings()
        assert settings.DB_PASSWORD == "secret_password"


class TestJobModelValidation:
    """Test Job model validation"""
    
    def test_job_creation_with_required_fields(self):
        """Test job creation with required fields"""
        # Valid job with both required fields
        job = Job(job_id="test-job", input_data='{"test": "data"}')
        assert job.job_id == "test-job"
        assert job.input_data == '{"test": "data"}'
        assert job.status == JobStatus.PENDING  # Default value
    
    def test_job_status_enum_assignment(self):
        """Test job status enum value assignment"""
        job = Job(job_id="test-job", input_data='{"test": "data"}')
        
        # Valid status assignments
        for status in JobStatus:
            job.status = status
            assert job.status == status
        
        # String values that match enum values are accepted
        job.status = "pending"
        assert job.status == JobStatus.PENDING
    
    def test_job_optional_fields_are_none(self):
        """Test that optional fields default to None"""
        job = Job(job_id="test-job", input_data='{"test": "data"}')
        
        assert job.result_data is None
        assert job.error_message is None
        assert job.feature_set_hash is None
        assert job.data_window_start is None
        assert job.data_window_end is None
        assert job.completed_at is None
        assert job.user_id is None

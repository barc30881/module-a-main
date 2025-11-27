"""
Database Configuration and Session Management

⚠️ IMPORTANT: Database Schema Management
We use Alembic for ALL database schema changes. Do NOT use SQLModel.metadata.create_all().

To initialize or update the database schema:
    alembic upgrade head

To create a new migration:
    alembic revision --autogenerate -m "description of changes"

Why not create_all()?
1. Conflicts with Alembic migration tracking
2. Doesn't import model modules, so tables aren't created
3. No migration history for rollbacks
4. Can't track schema changes across deployments

See alembic/README for full migration guide.
"""
from sqlmodel import create_engine, Session
from app.core.config import settings

# Create engine with connection pooling
engine = create_engine(
    settings.DATABASE_URL,
    pool_size=20,
    max_overflow=0,
    pool_pre_ping=True,
    pool_recycle=3600,
    echo=False  # Set to True for SQL debugging
)


def get_session():
    """
    Get database session.
    Use as dependency in FastAPI endpoints.
    
    Example:
        @app.get("/items")
        def get_items(session: Session = Depends(get_session)):
            items = session.exec(select(Item)).all()
            return items
    """
    with Session(engine) as session:
        yield session

# Database Migrations with Alembic

## 🎯 Migration Strategy

**We use Alembic exclusively for all database schema changes.**

⚠️ **IMPORTANT**: Do NOT use `SQLModel.metadata.create_all()` - it conflicts with Alembic's migration tracking.

## Why Alembic Only?

1. **Migration History**: Tracks all schema changes with version control
2. **Rollback Support**: Can revert to any previous schema version
3. **Team Collaboration**: Everyone applies same migrations in same order
4. **Production Safety**: Test migrations before deploying
5. **Audit Trail**: Know exactly when and why schema changed

## Common Commands

### Initialize Database (First Time)
```bash
# Apply all migrations to bring database to latest version
alembic upgrade head
```

### Create a New Migration
```bash
# Auto-generate migration from model changes
alembic revision --autogenerate -m "add new column to users table"

# Or create empty migration template
alembic revision -m "custom migration"
```

### Apply Migrations
```bash
# Upgrade to latest version
alembic upgrade head

# Upgrade by specific number of versions
alembic upgrade +1

# Upgrade to specific revision
alembic upgrade abc123
```

### Rollback Migrations
```bash
# Downgrade one version
alembic downgrade -1

# Downgrade to specific revision
alembic downgrade abc123

# Downgrade all (⚠️ DANGER: drops all tables)
alembic downgrade base
```

### Check Status
```bash
# Show current version
alembic current

# Show migration history
alembic history

# Show pending migrations
alembic history --verbose
```

## Migration Workflow

### 1. Make Model Changes
```python
# app/models/user.py
class User(SQLModel, table=True):
    id: int = Field(primary_key=True)
    email: str = Field(index=True)
    full_name: str  # ← NEW FIELD
```

### 2. Generate Migration
```bash
alembic revision --autogenerate -m "add full_name to user"
```

### 3. Review Generated Migration
```python
# alembic/versions/abc123_add_full_name_to_user.py
def upgrade():
    op.add_column('user', sa.Column('full_name', sa.String(), nullable=True))

def downgrade():
    op.drop_column('user', 'full_name')
```

### 4. Test Migration
```bash
# Apply
alembic upgrade head

# Test rollback
alembic downgrade -1

# Re-apply
alembic upgrade head
```

### 5. Commit to Git
```bash
git add alembic/versions/abc123_add_full_name_to_user.py
git commit -m "feat: add full_name field to User model"
```

## Production Deployment

```bash
# 1. Pull latest code
git pull

# 2. Apply migrations
alembic upgrade head

# 3. Restart application
systemctl restart module-a-api
```

## Troubleshooting

### "Target database is not up to date"
```bash
# Check current version
alembic current

# Check migration history
alembic history

# Apply missing migrations
alembic upgrade head
```

### "Can't locate revision identified by 'xyz'"
```bash
# This means your local alembic/versions/ is out of sync
git pull  # Get latest migrations
alembic upgrade head
```

### Reset Database (Development Only)
```bash
# ⚠️ WARNING: This deletes ALL data!
alembic downgrade base  # Drop all tables
alembic upgrade head    # Recreate from migrations
```

## Best Practices

✅ **DO**:
- Always use `alembic revision --autogenerate` for schema changes
- Review generated migrations before applying
- Test migrations locally before committing
- Include both `upgrade()` and `downgrade()` functions
- Use descriptive migration messages
- Commit migrations with related code changes

❌ **DON'T**:
- Use `SQLModel.metadata.create_all()` (conflicts with Alembic)
- Edit existing migration files after they're applied
- Skip migrations or apply them out of order
- Delete migration files
- Modify the database schema manually

## Migration File Structure

```
alembic/
├── README.md           ← This file
├── env.py              ← Alembic configuration
├── script.py.mako      ← Migration template
└── versions/
    ├── d0105fd9ee2f_add_job_table.py
    └── abc123_your_new_migration.py
```

## Environment Configuration

Alembic reads database connection from environment variables:

```bash
# .env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=module_a
DB_USER=moduleauser
DB_PASSWORD=your_password
```

Or in production from Secret Manager:
```bash
USE_SECRET_MANAGER=true
ENVIRONMENT=production
```

## Testing Migrations

### In CI/CD
```bash
# Run in test database
export DB_NAME=module_a_test
alembic upgrade head
pytest tests/
alembic downgrade base  # Cleanup
```

### Locally
```bash
# Use SQLite for quick testing
export DATABASE_URL="sqlite:///./test.db"
alembic upgrade head
# Test your code
alembic downgrade base
rm test.db
```

## Getting Help

```bash
# Show all available commands
alembic --help

# Show help for specific command
alembic upgrade --help
```

## References

- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [SQLModel Documentation](https://sqlmodel.tiangolo.com/)
- [FastAPI + Alembic Guide](https://fastapi.tiangolo.com/advanced/sql-databases-alembic/)

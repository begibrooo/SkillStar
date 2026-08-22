# SkillStar Project Rules & Guidelines

1. **Clean Code & Architecture**:
   - Maintain Modular Monolith separation (api, bot, models, services, repositories).
   - Business logic must reside in services, not directly in handlers or routes.
   - All database queries must run through the repository layer.
   - No hardcoded secrets. Use environment variables via `config/settings.py`.

2. **Async Operations**:
   - Utilize async/await for all network, API, database, and Bot interactions.
   - Use SQLAlchemy async sessions (`AsyncSessionLocal`) cleanly via context managers or dependencies.

3. **Database & ORM**:
   - Do not modify database tables manually. Always use Alembic migrations (`alembic revision --autogenerate`).
   - Keep models mapped strictly via SQLAlchemy 2.0 style (`Mapped` and `mapped_column`).

4. **Bot Design**:
   - Register modular command routers to keep handlers lightweight.
   - Verify roles and permissions through database queries rather than hardcoded usernames.

5. **Testing**:
   - Write unit tests for all services, handlers, and endpoints.
   - Mock external API requests and database boundaries in testing.

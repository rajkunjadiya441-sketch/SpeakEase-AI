"""CLI script to run Alembic migrations and seed initial SpeakEase AI data."""
from pathlib import Path
import sys

from alembic import command
from alembic.config import Config

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_database_url
from app.database.seed import seed_database
from app.database.session import get_session_factory, normalize_database_url


def main() -> None:
    db_url = get_database_url()
    if not db_url:
        raise SystemExit("DATABASE_URL environment variable must be set before initializing the database.")

    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", normalize_database_url(db_url).replace("%", "%%"))
    command.upgrade(alembic_cfg, "head")

    session_factory = get_session_factory()
    with session_factory() as db:
        counts = seed_database(db)
    print("Database initialized and seeded:", counts)


if __name__ == "__main__":
    main()

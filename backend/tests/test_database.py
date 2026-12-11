"""Database schema, Alembic migration, constraint, and seed verification tests."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
import uuid

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.base import Base
from app.database.seed import seed_database
from app.database.session import create_db_engine, normalize_database_url
from app.models import Assignment, Exercise, Patient, Target, User


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(prefix="speakease-db-test-")
        self.addCleanup(self.temp.cleanup)
        self.db_path = Path(self.temp.name) / "test.db"
        self.db_url = f"sqlite:///{self.db_path}"
        self.engine = create_db_engine(self.db_url)
        self.addCleanup(self.engine.dispose)

    def test_url_normalization(self):
        self.assertEqual(
            normalize_database_url("postgres://u:p@host:5432/db"),
            "postgresql+psycopg://u:p@host:5432/db",
        )
        self.assertEqual(
            normalize_database_url("postgresql://u:p@host:5432/db"),
            "postgresql+psycopg://u:p@host:5432/db",
        )
        self.assertEqual(
            normalize_database_url("sqlite:///./local.db"),
            "sqlite:///./local.db",
        )

    def test_alembic_migrations_and_all_tables(self):
        cfg = Config(str(BACKEND_DIR / "alembic.ini"))
        cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
        cfg.set_main_option("sqlalchemy.url", self.db_url)

        command.upgrade(cfg, "head")
        inspector = inspect(self.engine)
        tables = set(inspector.get_table_names())
        expected = {
            "users",
            "patients",
            "targets",
            "exercises",
            "assignments",
            "attempts",
            "assessment_results",
            "progress",
            "recommendations",
            "daily_practice_sets",
            "daily_practice_items",
        }
        self.assertTrue(expected.issubset(tables), f"Missing tables: {expected - tables}")

        command.downgrade(cfg, "base")
        inspector = inspect(self.engine)
        self.assertFalse(expected & set(inspector.get_table_names()))

        command.upgrade(cfg, "head")
        inspector = inspect(self.engine)
        self.assertTrue(expected.issubset(set(inspector.get_table_names())))

    def test_constraints_and_reusable_exercise_assignments(self):
        Base.metadata.create_all(self.engine)
        SessionLocal = sessionmaker(bind=self.engine, expire_on_commit=False)

        with SessionLocal() as db:
            therapist = User(
                name="Therapist One",
                email="t1@example.com",
                password_hash="hashed_pw",
                role="therapist",
            )
            db.add(therapist)
            db.flush()

            p1 = Patient(therapist_id=therapist.id, name="P1", email="p1@example.com")
            p2 = Patient(therapist_id=therapist.id, name="P2", email="p2@example.com")
            db.add_all([p1, p2])
            db.flush()

            # Reusable library exercise assigned to two different patients
            lib_ex = Exercise(
                target_id=None,
                created_by_user_id=therapist.id,
                target_sound="/sh/",
                title="Reusable /sh/ Exercise",
                instructions="Speak clearly.",
                exercise_type="WORD_REPETITION",
                difficulty="INTERMEDIATE",
                level="WORD",
                content={"items": ["ship", "shoe"]},
                generation_source="SEED",
                status="APPROVED",
                is_library=True,
            )
            db.add(lib_ex)
            db.flush()

            a1 = Assignment(patient_id=p1.id, exercise_id=lib_ex.id, repetitions=3)
            a2 = Assignment(patient_id=p2.id, exercise_id=lib_ex.id, repetitions=5)
            db.add_all([a1, a2])
            db.commit()

            self.assertEqual(len(lib_ex.assignments), 2)

            # Unique constraint: same therapist + email fails
            db.add(Patient(therapist_id=therapist.id, name="Dup", email="p1@example.com"))
            with self.assertRaises(IntegrityError):
                db.commit()
            db.rollback()

            # Foreign key constraint: nonexistent patient fails
            db.add(Target(patient_id=uuid.uuid4(), target_type="SOUND", target_value="/s/"))
            with self.assertRaises(IntegrityError):
                db.commit()
            db.rollback()

            # Check constraint: invalid repetitions fails
            db.add(Assignment(patient_id=p1.id, exercise_id=lib_ex.id, repetitions=0))
            with self.assertRaises(IntegrityError):
                db.commit()
            db.rollback()

    def test_seed_is_idempotent_and_covers_library(self):
        Base.metadata.create_all(self.engine)
        SessionLocal = sessionmaker(bind=self.engine, expire_on_commit=False)

        with SessionLocal() as db:
            first = seed_database(db)
            self.assertGreater(first["users"], 0)
            self.assertGreater(first["patients"], 0)
            self.assertGreater(first["exercises"], 0)

            second = seed_database(db)
            self.assertEqual(second, {k: 0 for k in first})

            library = db.query(Exercise).filter(Exercise.is_library.is_(True)).all()
            sounds = {ex.target_sound for ex in library}
            self.assertEqual(sounds, {"/sh/", "/th/", "/r/", "/s/", "/l/"})
            categories = {ex.exercise_type for ex in library}
            self.assertEqual(
                categories,
                {
                    "SOUND_REPETITION",
                    "SYLLABLE_PRACTICE",
                    "WORD_REPETITION",
                    "MINIMAL_PAIRS",
                    "SENTENCE_READING",
                    "CONVERSATIONAL_PRACTICE",
                },
            )
            difficulties = {ex.difficulty for ex in library}
            self.assertEqual(difficulties, {"BEGINNER", "INTERMEDIATE", "ADVANCED"})


if __name__ == "__main__":
    unittest.main()

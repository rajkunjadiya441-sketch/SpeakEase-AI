"""Tests for therapist approval/rejection workflow, assignments, and daily practice sets."""
from datetime import date, datetime, timedelta, timezone
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.base import Base
from app.database.seed import seed_database
from app.database.session import get_engine, get_session_factory, reset_engine
from app.main import app


class WorkflowApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(prefix="speakease-wf-test-")
        self.addCleanup(self.temp.cleanup)
        self.db_path = Path(self.temp.name) / "wf_test.db"
        self._prev_db = os.environ.get("DATABASE_URL")
        os.environ["DATABASE_URL"] = f"sqlite:///{self.db_path}"
        reset_engine()
        Base.metadata.create_all(get_engine())
        with get_session_factory()() as db:
            seed_database(db)
        self.client = TestClient(app)
        demo = self.client.post("/auth/demo-session", json={"role": "therapist"}).json()
        self.headers = {"Authorization": f"Bearer {demo['access_token']}"}
        patients = self.client.get("/patients", headers=self.headers).json()["items"]
        self.emma = next(p for p in patients if p["name"] == "Emma Watson")
        self.liam = next(p for p in patients if p["name"] == "Liam Carter")

    def tearDown(self):
        reset_engine()
        if self._prev_db is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = self._prev_db

    def test_approval_rejection_and_invalid_transitions(self):
        # Create draft exercise for Emma's target
        targets = self.client.get(f"/targets?patient_id={self.emma['id']}", headers=self.headers).json()["items"]
        target_id = targets[0]["id"]

        draft = self.client.post(
            "/exercises",
            headers=self.headers,
            json={
                "target_id": target_id,
                "title": "Draft /sh/ Exercise",
                "instructions": "Speak slowly.",
                "exercise_type": "WORD_REPETITION",
                "difficulty": "BEGINNER",
                "level": "WORD",
                "content": {"items": ["ship", "shoe"]},
            },
        ).json()
        self.assertEqual(draft["status"], "DRAFT")

        # Draft cannot be assigned
        bad_assign = self.client.post(
            "/assignments",
            headers=self.headers,
            json={"patient_id": self.emma["id"], "exercise_id": draft["id"], "repetitions": 3},
        )
        self.assertEqual(bad_assign.status_code, 400)

        # Reject draft
        rejected = self.client.patch(
            f"/exercises/{draft['id']}/reject",
            headers=self.headers,
            json={"reason": "Too difficult for initial session"},
        )
        self.assertEqual(rejected.status_code, 200)
        self.assertEqual(rejected.json()["status"], "REJECTED")
        self.assertIsNotNone(rejected.json()["rejected_at"])

        # Rejected exercise cannot be assigned
        rej_assign = self.client.post(
            "/assignments",
            headers=self.headers,
            json={"patient_id": self.emma["id"], "exercise_id": draft["id"], "repetitions": 3},
        )
        self.assertEqual(rej_assign.status_code, 400)

        # Approve (after reconsideration)
        approved = self.client.patch(f"/exercises/{draft['id']}/approve", headers=self.headers)
        self.assertEqual(approved.status_code, 200)
        self.assertEqual(approved.json()["status"], "APPROVED")
        self.assertIsNotNone(approved.json()["approved_at"])

        # Cannot assign Emma's target-specific exercise to Liam
        wrong_patient = self.client.post(
            "/assignments",
            headers=self.headers,
            json={"patient_id": self.liam["id"], "exercise_id": draft["id"], "repetitions": 3},
        )
        self.assertEqual(wrong_patient.status_code, 400)

        # Assign to Emma succeeds and transitions exercise to ASSIGNED
        assigned = self.client.post(
            "/assignments",
            headers=self.headers,
            json={"patient_id": self.emma["id"], "exercise_id": draft["id"], "repetitions": 2},
        )
        self.assertEqual(assigned.status_code, 201, assigned.text)
        as_id = assigned.json()["id"]

        # Invalid transitions on ASSIGNED exercise
        self.assertEqual(
            self.client.patch(f"/exercises/{draft['id']}/approve", headers=self.headers).status_code,
            409,
        )
        self.assertEqual(
            self.client.patch(f"/exercises/{draft['id']}/reject", headers=self.headers).status_code,
            409,
        )

        # Increment repetition twice -> IN_PROGRESS -> COMPLETED
        step1 = self.client.put(
            f"/assignments/{as_id}",
            headers=self.headers,
            json={"increment_repetition": True},
        )
        self.assertEqual(step1.status_code, 200)
        self.assertEqual(step1.json()["completed_repetitions"], 1)
        self.assertEqual(step1.json()["status"], "IN_PROGRESS")

        step2 = self.client.put(
            f"/assignments/{as_id}",
            headers=self.headers,
            json={"increment_repetition": True},
        )
        self.assertEqual(step2.status_code, 200)
        self.assertEqual(step2.json()["completed_repetitions"], 2)
        self.assertEqual(step2.json()["status"], "COMPLETED")

    def test_reusable_library_exercise_assignment_and_due_date_validation(self):
        lib_ex = self.client.get("/exercises?is_library=true&sound=/r/", headers=self.headers).json()["items"][0]

        # Past due date rejected
        yesterday = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
        past = self.client.post(
            "/assignments",
            headers=self.headers,
            json={
                "patient_id": self.emma["id"],
                "exercise_id": lib_ex["id"],
                "repetitions": 3,
                "due_date": yesterday,
            },
        )
        self.assertEqual(past.status_code, 422)

        # Reusable library exercise can be assigned to both Emma and Liam
        a1 = self.client.post(
            "/assignments",
            headers=self.headers,
            json={"patient_id": self.emma["id"], "exercise_id": lib_ex["id"], "repetitions": 3},
        )
        a2 = self.client.post(
            "/assignments",
            headers=self.headers,
            json={"patient_id": self.liam["id"], "exercise_id": lib_ex["id"], "repetitions": 4},
        )
        self.assertEqual(a1.status_code, 201, a1.text)
        self.assertEqual(a2.status_code, 201, a2.text)

    def test_daily_practice_set_management_and_patient_access(self):
        lib_items = self.client.get("/exercises?is_library=true", headers=self.headers).json()["items"][:2]
        tomorrow = (date.today() + timedelta(days=1)).isoformat()

        created = self.client.post(
            "/practice/daily",
            headers=self.headers,
            json={
                "patient_id": self.liam["id"],
                "practice_date": tomorrow,
                "title": "Tomorrow's /r/ Practice",
                "items": [
                    {"exercise_id": lib_items[0]["id"], "target_repetitions": 2},
                    {"exercise_id": lib_items[1]["id"], "target_repetitions": 1},
                ],
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        set_data = created.json()
        self.assertEqual(len(set_data["items"]), 2)
        set_id = set_data["id"]

        # Duplicate date for same patient rejected
        dup = self.client.post(
            "/practice/daily",
            headers=self.headers,
            json={
                "patient_id": self.liam["id"],
                "practice_date": tomorrow,
                "title": "Duplicate",
                "items": [{"exercise_id": lib_items[0]["id"], "target_repetitions": 2}],
            },
        )
        self.assertEqual(dup.status_code, 409)

        # Patient session for Emma cannot read Liam's daily set
        emma_auth = self.client.post(
            "/auth/demo-session",
            json={"role": "patient", "patient_id": self.emma["id"]},
        ).json()
        emma_headers = {"Authorization": f"Bearer {emma_auth['access_token']}"}
        self.assertEqual(self.client.get(f"/practice/daily/{set_id}", headers=emma_headers).status_code, 403)

        # Emma can read her own seeded daily practice set
        emma_sets = self.client.get(f"/practice/daily?patient_id={self.emma['id']}", headers=emma_headers)
        self.assertEqual(emma_sets.status_code, 200)
        self.assertGreaterEqual(emma_sets.json()["total"], 1)

        # Complete items in Liam's set
        item1_id = set_data["items"][0]["id"]
        item2_id = set_data["items"][1]["id"]
        self.client.patch(
            f"/practice/daily/{set_id}/items/{item1_id}",
            headers=self.headers,
            json={"completed_repetitions": 2},
        )
        final = self.client.patch(
            f"/practice/daily/{set_id}/items/{item2_id}",
            headers=self.headers,
            json={"increment_repetition": True},
        )
        self.assertEqual(final.status_code, 200)
        self.assertEqual(final.json()["status"], "COMPLETED")


if __name__ == "__main__":
    unittest.main()

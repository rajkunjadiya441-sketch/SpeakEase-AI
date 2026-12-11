"""Tests for Auth, RBAC, Ownership, Patients, Targets, and Exercises CRUD APIs."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
import uuid

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database.base import Base
from app.database.seed import seed_database
from app.database.session import get_engine, get_session_factory, reset_engine
from app.main import app


class CrudApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(prefix="speakease-api-test-")
        self.addCleanup(self.temp.cleanup)
        self.db_path = Path(self.temp.name) / "api_test.db"
        self._prev_db = os.environ.get("DATABASE_URL")
        os.environ["DATABASE_URL"] = f"sqlite:///{self.db_path}"
        reset_engine()
        Base.metadata.create_all(get_engine())
        with get_session_factory()() as db:
            seed_database(db)
        self.client = TestClient(app)

    def tearDown(self):
        reset_engine()
        if self._prev_db is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = self._prev_db

    def _register_therapist(self, email: str, password: str = "Secret123!") -> tuple[str, dict]:
        resp = self.client.post(
            "/auth/register",
            json={"name": "Dr. Test", "email": email, "password": password, "role": "therapist"},
        )
        self.assertEqual(resp.status_code, 201, resp.text)
        data = resp.json()
        self.assertNotIn("password_hash", data["user"])
        self.assertNotIn("password", data["user"])
        return data["access_token"], data["user"]

    def _headers(self, token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def test_auth_login_and_rbac_protection(self):
        # Protected endpoints reject unauthenticated requests
        self.assertEqual(self.client.get("/patients").status_code, 401)
        self.assertEqual(self.client.get("/targets").status_code, 401)
        self.assertEqual(self.client.get("/exercises").status_code, 401)

        token, user = self._register_therapist("t1@example.com", "MyPass123!")
        login = self.client.post("/auth/login", json={"email": "t1@example.com", "password": "MyPass123!"})
        self.assertEqual(login.status_code, 200)
        self.assertNotIn("password_hash", login.json()["user"])

        bad_login = self.client.post("/auth/login", json={"email": "t1@example.com", "password": "Wrong"})
        self.assertEqual(bad_login.status_code, 401)

        me = self.client.get("/auth/me", headers=self._headers(token))
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["email"], "t1@example.com")

        # Patient role cannot create patients
        p_reg = self.client.post(
            "/auth/register",
            json={"name": "Patient User", "email": "pat@example.com", "password": "Secret123!", "role": "patient"},
        )
        self.assertEqual(p_reg.status_code, 201)
        p_token = p_reg.json()["access_token"]
        forbidden = self.client.post(
            "/patients",
            headers=self._headers(p_token),
            json={"name": "New", "email": "new@example.com"},
        )
        self.assertEqual(forbidden.status_code, 403)

    def test_patient_crud_and_therapist_ownership_isolation(self):
        t1_token, _ = self._register_therapist("therapist1@example.com")
        t2_token, _ = self._register_therapist("therapist2@example.com")

        # Create patient under therapist 1
        created = self.client.post(
            "/patients",
            headers=self._headers(t1_token),
            json={"name": "Alex Rivera", "email": "alex@example.com", "phone": "555-0100", "status": "Active"},
        )
        self.assertEqual(created.status_code, 201, created.text)
        pid = created.json()["id"]

        # Therapist 1 sees Alex; Therapist 2 does NOT
        list_t1 = self.client.get("/patients", headers=self._headers(t1_token)).json()
        self.assertEqual(list_t1["total"], 1)
        list_t2 = self.client.get("/patients", headers=self._headers(t2_token)).json()
        self.assertEqual(list_t2["total"], 0)

        # Therapist 2 cannot read/update/delete Alex
        self.assertEqual(self.client.get(f"/patients/{pid}", headers=self._headers(t2_token)).status_code, 403)
        self.assertEqual(
            self.client.put(f"/patients/{pid}", headers=self._headers(t2_token), json={"name": "Hijack"}).status_code,
            403,
        )
        self.assertEqual(self.client.delete(f"/patients/{pid}", headers=self._headers(t2_token)).status_code, 403)

        # Update & archive under Therapist 1
        upd = self.client.put(
            f"/patients/{pid}",
            headers=self._headers(t1_token),
            json={"status": "Needs Attention", "notes": "Updated notes"},
        )
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.json()["status"], "Needs Attention")

        arc = self.client.delete(f"/patients/{pid}", headers=self._headers(t1_token))
        self.assertEqual(arc.status_code, 200)
        self.assertTrue(arc.json()["archived"])
        self.assertEqual(self.client.get(f"/patients/{pid}", headers=self._headers(t1_token)).status_code, 404)

    def test_targets_crud_and_validation(self):
        t1_token, _ = self._register_therapist("t1@targets.example.com")
        t2_token, _ = self._register_therapist("t2@targets.example.com")
        pid = self.client.post(
            "/patients",
            headers=self._headers(t1_token),
            json={"name": "Pat", "email": "pat@targets.example.com"},
        ).json()["id"]

        # Invalid target type rejected
        bad = self.client.post(
            "/targets",
            headers=self._headers(t1_token),
            json={"patient_id": pid, "target_type": "INVALID", "target_value": "/s/"},
        )
        self.assertEqual(bad.status_code, 422)

        # Cross-therapist target creation rejected
        cross = self.client.post(
            "/targets",
            headers=self._headers(t2_token),
            json={"patient_id": pid, "target_type": "SOUND", "target_value": "/s/"},
        )
        self.assertEqual(cross.status_code, 403)

        created = self.client.post(
            "/targets",
            headers=self._headers(t1_token),
            json={
                "patient_id": pid,
                "target_type": "SOUND",
                "target_value": "/sh/",
                "examples": ["ship", "shoe"],
                "description": "Voiceless palato-alveolar fricative",
            },
        )
        self.assertEqual(created.status_code, 201)
        tid = created.json()["id"]

        fetched = self.client.get(f"/targets/{tid}", headers=self._headers(t1_token))
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.json()["examples"], ["ship", "shoe"])

        updated = self.client.put(
            f"/targets/{tid}",
            headers=self._headers(t1_token),
            json={"difficulty": "Intermediate", "examples": "ship, ocean, wash"},
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["examples"], ["ship", "ocean", "wash"])

        deleted = self.client.delete(f"/targets/{tid}", headers=self._headers(t1_token))
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(self.client.get(f"/targets/{tid}", headers=self._headers(t1_token)).status_code, 404)

    def test_exercises_crud_and_library_filtering(self):
        # Demo therapist owns seeded patients & can browse seeded library
        demo = self.client.post("/auth/demo-session", json={"role": "therapist"})
        self.assertEqual(demo.status_code, 200)
        token = demo.json()["access_token"]

        # Filter library by sound, difficulty, exercise_type, level
        sh_lib = self.client.get(
            "/exercises?sound=/sh/&is_library=true",
            headers=self._headers(token),
        )
        self.assertEqual(sh_lib.status_code, 200)
        self.assertEqual(sh_lib.json()["total"], 6)

        adv = self.client.get(
            "/exercises?difficulty=ADVANCED&exercise_type=CONVERSATIONAL_PRACTICE&is_library=true",
            headers=self._headers(token),
        )
        self.assertEqual(adv.status_code, 200)
        self.assertEqual(adv.json()["total"], 5)

        # Manual exercise creation always starts as DRAFT
        created = self.client.post(
            "/exercises",
            headers=self._headers(token),
            json={
                "target_sound": "/l/",
                "title": "Custom /l/ Practice",
                "instructions": "Lift tongue tip clearly.",
                "exercise_type": "WORD_REPETITION",
                "difficulty": "Intermediate",
                "level": "WORD",
                "content": {"items": ["light", "leaf"], "prompt": "Light, Leaf"},
            },
        )
        self.assertEqual(created.status_code, 201, created.text)
        ex = created.json()
        self.assertEqual(ex["status"], "DRAFT")
        self.assertEqual(ex["difficulty"], "INTERMEDIATE")

        upd = self.client.put(
            f"/exercises/{ex['id']}",
            headers=self._headers(token),
            json={"title": "Updated /l/ Practice"},
        )
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.json()["title"], "Updated /l/ Practice")

        deleted = self.client.delete(f"/exercises/{ex['id']}", headers=self._headers(token))
        self.assertEqual(deleted.status_code, 200)
        self.assertFalse(deleted.json()["archived"])

        # Seeded assigned exercise (ex-1) archives instead of physical delete
        patients = self.client.get("/patients", headers=self._headers(token)).json()["items"]
        emma = next(p for p in patients if p["name"] == "Emma Watson")
        ex_list = self.client.get(f"/exercises?patient_id={emma['id']}&is_library=false", headers=self._headers(token)).json()["items"]
        assigned_ex = next(e for e in ex_list if e["status"] == "ASSIGNED")
        arch = self.client.delete(f"/exercises/{assigned_ex['id']}", headers=self._headers(token))
        self.assertEqual(arch.status_code, 200)
        self.assertTrue(arch.json()["archived"])


if __name__ == "__main__":
    unittest.main()

"""Tests for LLM exercise generation service, validation, duplicate detection, and error handling."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import httpx
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.api.exercises import get_optional_llm_provider
from app.database.base import Base
from app.database.seed import seed_database
from app.database.session import get_engine, get_session_factory, reset_engine
from app.main import app
from app.services.llm_provider import BaseLLMProvider, LLMError


class StubLLMProvider(BaseLLMProvider):
    def __init__(self, response_text: str | Exception):
        self.response_text = response_text

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        if isinstance(self.response_text, Exception):
            raise self.response_text
        return self.response_text


class GenerationTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(prefix="speakease-gen-test-")
        self.addCleanup(self.temp.cleanup)
        self.db_path = Path(self.temp.name) / "gen_test.db"
        self._prev_db = os.environ.get("DATABASE_URL")
        self._prev_provider = os.environ.get("LLM_PROVIDER")
        self._prev_key = os.environ.get("LLM_API_KEY")
        os.environ["DATABASE_URL"] = f"sqlite:///{self.db_path}"
        os.environ.pop("LLM_PROVIDER", None)
        os.environ.pop("LLM_API_KEY", None)
        reset_engine()
        Base.metadata.create_all(get_engine())
        with get_session_factory()() as db:
            seed_database(db)
        self.client = TestClient(app)
        demo = self.client.post("/auth/demo-session", json={"role": "therapist"}).json()
        self.headers = {"Authorization": f"Bearer {demo['access_token']}"}
        self.addCleanup(app.dependency_overrides.clear)

    def tearDown(self):
        app.dependency_overrides.clear()
        reset_engine()
        if self._prev_db is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = self._prev_db
        if self._prev_provider is not None:
            os.environ["LLM_PROVIDER"] = self._prev_provider
        if self._prev_key is not None:
            os.environ["LLM_API_KEY"] = self._prev_key

    def _base_payload(self, **overrides):
        data = {
            "target_value": "/sh/",
            "target_type": "SOUND",
            "level": "WORD",
            "difficulty": "INTERMEDIATE",
            "exercise_type": "WORD_REPETITION",
            "count": 2,
            "example_words": ["ship", "shoe"],
        }
        data.update(overrides)
        return data

    def test_missing_credentials_returns_clear_error_and_library_remains_available(self):
        resp = self.client.post("/exercises/generate", headers=self.headers, json=self._base_payload())
        self.assertEqual(resp.status_code, 503)
        self.assertIn("not configured", resp.json()["detail"])

        # Predefined library remains operational
        lib = self.client.get("/exercises?is_library=true", headers=self.headers)
        self.assertEqual(lib.status_code, 200)
        self.assertGreaterEqual(lib.json()["total"], 30)

    def test_valid_generation_persists_as_draft_and_detects_duplicates(self):
        valid_json = json.dumps(
            {
                "exercises": [
                    {
                        "title": "SH Sound Word Practice",
                        "target_sound": "/sh/",
                        "level": "WORD",
                        "difficulty": "INTERMEDIATE",
                        "exercise_type": "WORD_REPETITION",
                        "instructions": "Read each word clearly.",
                        "content": {"items": ["Ship", "Shoe", "Shower", "Shiny"]},
                    }
                ]
            }
        )
        app.dependency_overrides[get_optional_llm_provider] = lambda: StubLLMProvider(valid_json)

        resp = self.client.post("/exercises/generate", headers=self.headers, json=self._base_payload(count=1))
        self.assertEqual(resp.status_code, 201, resp.text)
        body = resp.json()
        self.assertEqual(len(body["exercises"]), 1)
        ex = body["exercises"][0]
        self.assertEqual(ex["status"], "DRAFT")
        self.assertEqual(ex["generation_source"], "LLM")
        self.assertEqual(ex["target_sound"], "/sh/")

        # Second call with same title detects duplicate
        dup = self.client.post("/exercises/generate", headers=self.headers, json=self._base_payload(count=1))
        self.assertEqual(dup.status_code, 201)
        self.assertEqual(dup.json()["exercises"], [])
        self.assertEqual(dup.json()["skipped_duplicates"], 1)

    def test_invalid_json_missing_fields_and_wrong_target_rejected(self):
        bad_cases = [
            "not valid json at all",
            json.dumps({"exercises": [{"title": "Missing fields"}]}),
            json.dumps(
                {
                    "exercises": [
                        {
                            "title": "Wrong Sound Exercise",
                            "target_sound": "/r/",
                            "level": "WORD",
                            "difficulty": "INTERMEDIATE",
                            "exercise_type": "WORD_REPETITION",
                            "instructions": "Read each word clearly.",
                            "content": {"items": ["red", "rabbit"]},
                        }
                    ]
                }
            ),
            json.dumps(
                {
                    "exercises": [
                        {
                            "title": "Off-topic items",
                            "target_sound": "/sh/",
                            "level": "WORD",
                            "difficulty": "INTERMEDIATE",
                            "exercise_type": "WORD_REPETITION",
                            "instructions": "Read each word clearly.",
                            "content": {"items": ["apple", "banana", "dog"]},
                        }
                    ]
                }
            ),
        ]
        for bad_output in bad_cases:
            def _make_bad(out=bad_output):
                return lambda: StubLLMProvider(out)

            app.dependency_overrides[get_optional_llm_provider] = _make_bad()
            resp = self.client.post("/exercises/generate", headers=self.headers, json=self._base_payload())
            self.assertEqual(resp.status_code, 502, f"Expected 502 for {bad_output}, got {resp.status_code}: {resp.text}")

    def test_provider_errors_are_handled_cleanly(self):
        for exc, expected_code in [
            (LLMError(504, "LLM provider timed out"), 504),
            (LLMError(429, "Rate limit"), 429),
            (LLMError(503, "Provider unavailable"), 503),
        ]:
            def _make_provider(err=exc):
                return lambda: StubLLMProvider(err)

            app.dependency_overrides[get_optional_llm_provider] = _make_provider()
            resp = self.client.post("/exercises/generate", headers=self.headers, json=self._base_payload())
            self.assertEqual(resp.status_code, expected_code)


if __name__ == "__main__":
    unittest.main()

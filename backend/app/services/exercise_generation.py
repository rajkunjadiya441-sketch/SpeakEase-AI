"""Dedicated service for structured LLM speech exercise generation and validation."""
import re
import uuid

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.config import get_llm_settings
from app.models import Exercise, User
from app.repositories import ExerciseRepository, TargetRepository
from app.schemas import ExerciseGenerateRequest, GeneratedExercisesPayload
from app.schemas.exercise import normalize_target_sound
from app.security import verify_patient_access
from app.services.llm_provider import BaseLLMProvider, LLMError, get_llm_provider, parse_json_object

_SYSTEM_PROMPT = """You are a clinical speech-language pathology exercise designer.
Return ONLY valid JSON matching this schema:
{
  "exercises": [
    {
      "title": "string",
      "target_sound": "string (e.g. /sh/, /th/, /r/, /s/, /l/)",
      "level": "SOUND | SYLLABLE | WORD | PHRASE | SENTENCE | CONVERSATION",
      "difficulty": "BEGINNER | INTERMEDIATE | ADVANCED",
      "exercise_type": "SOUND_REPETITION | SYLLABLE_PRACTICE | WORD_REPETITION | MINIMAL_PAIRS | SENTENCE_READING | CONVERSATIONAL_PRACTICE",
      "instructions": "clear supportive clinical instructions",
      "content": {
        "prompt": "primary spoken prompt",
        "phonetic": "optional IPA or phonetic cue",
        "items": ["item 1", "item 2", "item 3"],
        "exampleWords": ["word1", "word2"],
        "referenceSentence": "optional model sentence"
      }
    }
  ]
}
Ensure every item genuinely targets the requested English speech sound by pronunciation (not mere spelling)."""

# Sound-specific phonetic/graphemic plausibility checks (not pure spelling matching,
# handles common English encodings of each phoneme like ocean/nation for /sh/ or city/ice for /s/).
_SOUND_PATTERNS: dict[str, re.Pattern[str]] = {
    "/sh/": re.compile(r"(sh|ti|ci|ss|si|ch|ocean|sugar|sure)", re.IGNORECASE),
    "/th/": re.compile(r"th", re.IGNORECASE),
    "/r/": re.compile(r"r", re.IGNORECASE),
    "/s/": re.compile(r"(s|ce|ci|cy|ps|sc)", re.IGNORECASE),
    "/l/": re.compile(r"l", re.IGNORECASE),
}


def _validate_target_relevance(
    requested_target: str,
    generated_target_sound: str,
    items: list[str],
    prompt: str | None,
) -> None:
    req_norm = normalize_target_sound(requested_target)
    gen_norm = normalize_target_sound(generated_target_sound)

    # If a canonical phoneme was requested, ensure the LLM didn't substitute a different sound.
    if req_norm in _SOUND_PATTERNS:
        if gen_norm and gen_norm != req_norm:
            raise LLMError(
                502,
                f"Generated exercise targeted '{generated_target_sound}' instead of requested '{requested_target}'.",
            )
        pattern = _SOUND_PATTERNS[req_norm]
        combined = " ".join([*items, prompt or ""]).strip()
        if not combined or not pattern.search(combined):
            raise LLMError(
                502,
                f"Generated content did not contain relevant practice items for target '{requested_target}'.",
            )
    else:
        # Word / phrase / scenario target: require non-empty content referencing target token(s)
        tokens = [tok.lower() for tok in re.findall(r"[a-zA-Z]{2,}", requested_target)]
        combined = " ".join([*items, prompt or ""]).lower()
        if not combined:
            raise LLMError(502, "Generated exercise content items cannot be empty.")
        if tokens and not any(tok in combined for tok in tokens):
            raise LLMError(
                502,
                f"Generated content was not relevant to requested target '{requested_target}'.",
            )


class ExerciseGenerationService:
    def __init__(self, db: Session, provider: BaseLLMProvider | None = None):
        self.db = db
        self._provider = provider
        self.exercise_repo = ExerciseRepository(db)
        self.target_repo = TargetRepository(db)

    def generate_and_persist(
        self,
        request: ExerciseGenerateRequest,
        current_user: User,
    ) -> tuple[list[Exercise], int]:
        settings = get_llm_settings()
        max_allowed = settings["max_generated_exercises"]
        if request.count > max_allowed:
            raise LLMError(
                422,
                f"Requested count {request.count} exceeds configured maximum ({max_allowed}).",
            )

        target_id: uuid.UUID | None = None
        target_value = request.target_value.strip()
        if request.target_id is not None:
            target = self.target_repo.get_by_id(request.target_id)
            if target is None:
                raise LLMError(404, "Target not found.")
            verify_patient_access(self.db, target.patient_id, current_user)
            target_id = target.id
            if not target_value:
                target_value = target.target_value

        provider = self._provider if self._provider is not None else get_llm_provider()
        user_prompt = self._build_user_prompt(request, target_value)
        raw_response = provider.generate_json(_SYSTEM_PROMPT, user_prompt)
        parsed_dict = parse_json_object(raw_response)

        try:
            validated = GeneratedExercisesPayload.model_validate(parsed_dict)
        except ValidationError as exc:
            raise LLMError(502, f"LLM output failed schema validation: {exc.errors()[0]['msg']}") from exc

        selected = validated.exercises[: request.count]
        to_persist: list[Exercise] = []
        seen_titles: set[str] = set()
        skipped_duplicates = 0

        canonical_sound = normalize_target_sound(target_value)
        for item in selected:
            clean_items = [entry.strip() for entry in item.content.items if entry.strip()]
            if not clean_items:
                raise LLMError(502, "LLM generated an exercise with empty content items.")

            _validate_target_relevance(
                target_value,
                item.target_sound,
                clean_items,
                item.content.prompt,
            )

            norm_title = item.title.strip().lower()
            sound_to_store = canonical_sound if canonical_sound in _SOUND_PATTERNS else normalize_target_sound(item.target_sound)
            if norm_title in seen_titles or self.exercise_repo.find_duplicate(item.title, sound_to_store, target_id):
                skipped_duplicates += 1
                continue
            seen_titles.add(norm_title)

            content_dict = item.content.model_dump(exclude_none=True)
            content_dict["items"] = clean_items
            content_dict.setdefault("prompt", ", ".join(clean_items[:4]))
            content_dict.setdefault("exampleWords", clean_items[:5])

            # Generated exercises are ALWAYS saved as DRAFT and never auto-approved or assigned.
            to_persist.append(
                Exercise(
                    target_id=target_id,
                    created_by_user_id=current_user.id,
                    target_sound=sound_to_store,
                    title=item.title.strip(),
                    instructions=item.instructions.strip(),
                    exercise_type=item.exercise_type,
                    difficulty=item.difficulty,
                    level=item.level,
                    content=content_dict,
                    generation_source="LLM",
                    status="DRAFT",
                    is_library=False,
                )
            )

        if not to_persist and skipped_duplicates == 0:
            raise LLMError(502, "No valid exercises were produced by the LLM.")

        persisted = self.exercise_repo.create_many(to_persist) if to_persist else []
        return persisted, skipped_duplicates

    def _build_user_prompt(self, request: ExerciseGenerateRequest, target_value: str) -> str:
        examples_text = ", ".join(request.example_words) if request.example_words else "none provided"
        notes_text = request.therapist_instructions.strip() or "none provided"
        return (
            f"Generate {request.count} English speech-therapy practice exercise(s).\n"
            f"- Target sound or word: {target_value}\n"
            f"- Target type: {request.target_type}\n"
            f"- Exercise level: {request.level}\n"
            f"- Difficulty tier: {request.difficulty}\n"
            f"- Exercise category/type: {request.exercise_type}\n"
            f"- Optional example words: {examples_text}\n"
            f"- Optional therapist instructions: {notes_text}\n"
            "Ensure exercises are clinically supportive, age-neutral, and match the requested level and difficulty."
        )

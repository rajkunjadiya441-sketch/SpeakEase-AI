"""Idempotent database seed data for SpeakEase AI.

Populates:
- Default therapist and patient demo accounts (passwords hashed via bcrypt)
- Initial patients, targets, assignments, and daily practice set
- Reusable phonetically verified Exercise Library across /sh/, /th/, /r/, /s/, /l/
"""
from datetime import date, datetime, timedelta, timezone
import os
import uuid

from sqlalchemy.orm import Session

from app.models import (
    Assignment,
    DailyPracticeItem,
    DailyPracticeSet,
    Exercise,
    Patient,
    Target,
    User,
)
from app.security.password import hash_password

SEED_NAMESPACE = uuid.UUID("7f3f9a14-2c6b-4d4a-9e08-1234567890ab")


def seed_uuid(key: str) -> uuid.UUID:
    return uuid.uuid5(SEED_NAMESPACE, key)


def _demo_password_hash() -> str:
    # Read optional local dev seed password from env; never expose via API.
    raw = os.getenv("SEED_DEMO_PASSWORD", "SpeakEaseDemo!2026")
    return hash_password(raw)


LIBRARY_EXERCISES: list[dict] = [
    # /sh/ library (6 categories across BEGINNER, INTERMEDIATE, ADVANCED)
    {
        "key": "lib-sh-sound",
        "target_sound": "/sh/",
        "title": "/sh/ Sound Isolation & Breath Flow",
        "instructions": "Round your lips gently as if saying 'shhh'. Keep a steady stream of air without vibrating your vocal cords.",
        "exercise_type": "SOUND_REPETITION",
        "difficulty": "BEGINNER",
        "level": "SOUND",
        "content": {
            "prompt": "/ʃ/ ... /ʃ/ ... /ʃ/",
            "phonetic": "/ʃ/",
            "items": ["shhh", "sh-sh-sh", "sh"],
            "exampleWords": ["ship", "shoe", "wash"],
            "referenceSentence": "Hold a smooth, quiet shhh sound for two seconds.",
        },
    },
    {
        "key": "lib-sh-syllable",
        "target_sound": "/sh/",
        "title": "/sh/ Syllable Combinations",
        "instructions": "Start with a clear /sh/ and glide smoothly into each vowel without pausing.",
        "exercise_type": "SYLLABLE_PRACTICE",
        "difficulty": "INTERMEDIATE",
        "level": "SYLLABLE",
        "content": {
            "prompt": "sha - she - shi - sho - shu",
            "phonetic": "/ʃɑː ʃiː ʃɪ ʃoʊ ʃuː/",
            "items": ["sha", "she", "shi", "sho", "shu"],
            "exampleWords": ["sha", "she", "sho"],
            "referenceSentence": "Repeat each syllable cleanly at a steady rhythm.",
        },
    },
    {
        "key": "lib-sh-word",
        "target_sound": "/sh/",
        "title": "/sh/ Word Repetition: Initial & Final",
        "instructions": "Pronounce each word clearly, rounding your lips on the /sh/ sound at the beginning or end.",
        "exercise_type": "WORD_REPETITION",
        "difficulty": "INTERMEDIATE",
        "level": "WORD",
        "content": {
            "prompt": "Ship, Shoe, Ocean, Wash",
            "phonetic": "/ʃɪp/, /ʃuː/, /ˈoʊʃən/, /wɑːʃ/",
            "items": ["Ship", "Shoe", "Shower", "Ocean", "Wash"],
            "exampleWords": ["ship", "shoe", "ocean", "wash"],
            "referenceSentence": "Notice that 'ocean' uses the /sh/ sound even though it is spelled with 'c'.",
        },
    },
    {
        "key": "lib-sh-minimal",
        "target_sound": "/sh/",
        "title": "Minimal Pairs: /s/ vs. /sh/",
        "instructions": "Contrast the flat tongue tip /s/ with the rounded, pulled-back /sh/ in each word pair.",
        "exercise_type": "MINIMAL_PAIRS",
        "difficulty": "INTERMEDIATE",
        "level": "WORD",
        "content": {
            "prompt": "Sip — Ship | Seat — Sheet | See — She",
            "phonetic": "/sɪp/ vs /ʃɪp/",
            "items": ["Sip - Ship", "Seat - Sheet", "See - She", "Save - Shave"],
            "exampleWords": ["sip", "ship", "seat", "sheet"],
            "referenceSentence": "Take a sip, then watch the ship.",
        },
    },
    {
        "key": "lib-sh-sentence",
        "target_sound": "/sh/",
        "title": "/sh/ Sentence Reading Fluency",
        "instructions": "Read the full sentence at a natural speaking pace while keeping every /sh/ crisp.",
        "exercise_type": "SENTENCE_READING",
        "difficulty": "ADVANCED",
        "level": "SENTENCE",
        "content": {
            "prompt": "She washed her shiny shoes near the ocean shore.",
            "phonetic": "/ʃiː wɑːʃt hɜːr ˈʃaɪni ʃuːz nɪr ði ˈoʊʃən ʃɔːr/",
            "items": [
                "She washed her shiny shoes near the ocean shore.",
                "The fishing ship anchored safely before the storm.",
            ],
            "exampleWords": ["she", "washed", "shiny", "shoes", "ocean", "shore"],
            "referenceSentence": "She washed her shiny shoes near the ocean shore.",
        },
    },
    {
        "key": "lib-sh-conversation",
        "target_sound": "/sh/",
        "title": "Everyday Conversation: Shoe Shop Visit",
        "instructions": "Practise this realistic shop conversation aloud with natural intonation.",
        "exercise_type": "CONVERSATIONAL_PRACTICE",
        "difficulty": "ADVANCED",
        "level": "CONVERSATION",
        "content": {
            "prompt": "Could you show me the waterproof shoes on the top shelf, please?",
            "phonetic": "Natural conversational cadence",
            "items": [
                "Could you show me the waterproof shoes on the top shelf, please?",
                "Sure, I should have your size in the backroom.",
            ],
            "exampleWords": ["show", "shoes", "shelf", "sure", "should"],
            "referenceSentence": "Speak politely as if talking to a store associate.",
        },
    },

    # /th/ library
    {
        "key": "lib-th-sound",
        "target_sound": "/th/",
        "title": "Voiceless /th/ Tongue Placement",
        "instructions": "Gently place the tip of your tongue between your upper and lower front teeth and blow air softly.",
        "exercise_type": "SOUND_REPETITION",
        "difficulty": "BEGINNER",
        "level": "SOUND",
        "content": {
            "prompt": "/θ/ ... /θ/ ... /θ/",
            "phonetic": "/θ/",
            "items": ["thhh", "th-th-th"],
            "exampleWords": ["three", "think", "bath"],
            "referenceSentence": "Keep airflow gentle without biting down on your tongue.",
        },
    },
    {
        "key": "lib-th-syllable",
        "target_sound": "/th/",
        "title": "/th/ Syllable Practice",
        "instructions": "Place your tongue lightly between your teeth before releasing each vowel.",
        "exercise_type": "SYLLABLE_PRACTICE",
        "difficulty": "INTERMEDIATE",
        "level": "SYLLABLE",
        "content": {
            "prompt": "tha - thee - thi - tho - thu",
            "phonetic": "/θɑː θiː θɪ θoʊ θuː/",
            "items": ["tha", "thee", "thi", "tho", "thu"],
            "exampleWords": ["tha", "thee", "tho"],
            "referenceSentence": "Avoid replacing /θ/ with /f/ or /t/.",
        },
    },
    {
        "key": "lib-th-word",
        "target_sound": "/th/",
        "title": "/th/ Word Practice: Initial, Medial & Final",
        "instructions": "Say each word clearly, checking tongue placement on every voiceless /th/.",
        "exercise_type": "WORD_REPETITION",
        "difficulty": "INTERMEDIATE",
        "level": "WORD",
        "content": {
            "prompt": "Three, Think, Author, Bath",
            "phonetic": "/θriː/, /θɪŋk/, /ˈɔːθər/, /bæθ/",
            "items": ["Three", "Think", "Thank", "Author", "Birthday", "Bath"],
            "exampleWords": ["three", "think", "author", "bath"],
            "referenceSentence": "Think of three things before Thursday.",
        },
    },
    {
        "key": "lib-th-minimal",
        "target_sound": "/th/",
        "title": "Minimal Pairs: /th/ vs. /f/ and /t/",
        "instructions": "Contrast tongue-between-teeth /th/ against lip-teeth /f/ and tongue-ridge /t/.",
        "exercise_type": "MINIMAL_PAIRS",
        "difficulty": "INTERMEDIATE",
        "level": "WORD",
        "content": {
            "prompt": "Three — Free | Thin — Tin | Bath — Bat",
            "phonetic": "/θriː/ vs /friː/",
            "items": ["Three - Free", "Thin - Tin", "Thought - Fought", "Bath - Bat"],
            "exampleWords": ["three", "free", "thin", "tin"],
            "referenceSentence": "Three free tickets for the theater.",
        },
    },
    {
        "key": "lib-th-sentence",
        "target_sound": "/th/",
        "title": "/th/ Sentence Reading Practice",
        "instructions": "Read both sentences smoothly while maintaining crisp dental fricatives.",
        "exercise_type": "SENTENCE_READING",
        "difficulty": "ADVANCED",
        "level": "SENTENCE",
        "content": {
            "prompt": "The author thanked thirty thoughtful readers on Thursday.",
            "phonetic": "/ði ˈɔːθər θæŋkt ˈθɜːrti ˈθɔːtfəl ˈriːdərz ɑːn ˈθɜːrzdeɪ/",
            "items": [
                "The author thanked thirty thoughtful readers on Thursday.",
                "Beth took three deep breaths along the footpath.",
            ],
            "exampleWords": ["author", "thanked", "thirty", "thoughtful", "Thursday"],
            "referenceSentence": "The author thanked thirty thoughtful readers on Thursday.",
        },
    },
    {
        "key": "lib-th-conversation",
        "target_sound": "/th/",
        "title": "Everyday Conversation: Café Order",
        "instructions": "Practise ordering politely with clear /th/ articulation on numbers and gratitude phrases.",
        "exercise_type": "CONVERSATIONAL_PRACTICE",
        "difficulty": "ADVANCED",
        "level": "CONVERSATION",
        "content": {
            "prompt": "Hello, may I have three cups of herbal tea, please? Thank you!",
            "phonetic": "Natural conversational cadence",
            "items": [
                "Hello, may I have three cups of herbal tea, please? Thank you!",
                "I think that will be everything for today, thanks.",
            ],
            "exampleWords": ["three", "think", "thank you", "thanks"],
            "referenceSentence": "Speak with comfortable conversational volume.",
        },
    },

    # /r/ library
    {
        "key": "lib-r-sound",
        "target_sound": "/r/",
        "title": "/r/ Sound Isolation & Tongue Tension",
        "instructions": "Keep your lips relaxed (avoid rounding like /w/) and raise the sides of your tongue against your upper back teeth.",
        "exercise_type": "SOUND_REPETITION",
        "difficulty": "BEGINNER",
        "level": "SOUND",
        "content": {
            "prompt": "/r/ ... /r/ ... /r/",
            "phonetic": "/ɹ/",
            "items": ["rrrr", "er-er-er"],
            "exampleWords": ["red", "rabbit", "car"],
            "referenceSentence": "Hold a smooth /r/ without letting your lips pucker forward.",
        },
    },
    {
        "key": "lib-r-syllable",
        "target_sound": "/r/",
        "title": "/r/ Syllable Transitions",
        "instructions": "Anchor your tongue sides first, then open smoothly into each vowel.",
        "exercise_type": "SYLLABLE_PRACTICE",
        "difficulty": "INTERMEDIATE",
        "level": "SYLLABLE",
        "content": {
            "prompt": "ra - ree - ri - ro - roo",
            "phonetic": "/ɹɑː ɹiː ɹɪ ɹoʊ ɹuː/",
            "items": ["ra", "ree", "ri", "ro", "roo", "ar", "or", "air"],
            "exampleWords": ["ra", "ree", "ar", "air"],
            "referenceSentence": "Practise both initial /r/ and vowel-r endings.",
        },
    },
    {
        "key": "lib-r-word",
        "target_sound": "/r/",
        "title": "/r/ Word Repetition Across Positions",
        "instructions": "Articulate initial, medial, and final /r/ words steadily without substituting /w/.",
        "exercise_type": "WORD_REPETITION",
        "difficulty": "INTERMEDIATE",
        "level": "WORD",
        "content": {
            "prompt": "Red, Rabbit, Mirror, Car",
            "phonetic": "/ɹɛd/, /ˈɹæbɪt/, /ˈmɪɹər/, /kɑːɹ/",
            "items": ["Red", "Rabbit", "River", "Mirror", "Umbrella", "Car"],
            "exampleWords": ["red", "rabbit", "mirror", "car"],
            "referenceSentence": "Park the red car near the river.",
        },
    },
    {
        "key": "lib-r-minimal",
        "target_sound": "/r/",
        "title": "Minimal Pairs: /r/ vs. /w/",
        "instructions": "Keep lips relaxed for the /r/ words and notice the rounded lips only on /w/ words.",
        "exercise_type": "MINIMAL_PAIRS",
        "difficulty": "INTERMEDIATE",
        "level": "WORD",
        "content": {
            "prompt": "Red — Wed | Right — White | Ring — Wing",
            "phonetic": "/ɹɛd/ vs /wɛd/",
            "items": ["Red - Wed", "Right - White", "Ring - Wing", "Rake - Wake"],
            "exampleWords": ["red", "wed", "right", "white"],
            "referenceSentence": "Turn right toward the white house.",
        },
    },
    {
        "key": "lib-r-sentence",
        "target_sound": "/r/",
        "title": "/r/ Sentence Reading Fluency",
        "instructions": "Read clearly with steady phrasing across multiple /r/ positions.",
        "exercise_type": "SENTENCE_READING",
        "difficulty": "ADVANCED",
        "level": "SENTENCE",
        "content": {
            "prompt": "Rachel carried a red umbrella across the rainy market.",
            "phonetic": "/ˈɹeɪtʃəl ˈkæɹid ə ɹɛd ʌmˈbɹɛlə əˈkɹɔːs ðə ˈɹeɪni ˈmɑːɹkɪt/",
            "items": [
                "Rachel carried a red umbrella across the rainy market.",
                "Four bright stars appeared over the quiet harbor.",
            ],
            "exampleWords": ["Rachel", "carried", "red", "umbrella", "rainy", "market"],
            "referenceSentence": "Rachel carried a red umbrella across the rainy market.",
        },
    },
    {
        "key": "lib-r-conversation",
        "target_sound": "/r/",
        "title": "Everyday Conversation: Asking for Directions",
        "instructions": "Practise asking and confirming street directions clearly.",
        "exercise_type": "CONVERSATIONAL_PRACTICE",
        "difficulty": "ADVANCED",
        "level": "CONVERSATION",
        "content": {
            "prompt": "Excuse me, is the train station right around the corner from here?",
            "phonetic": "Natural conversational cadence",
            "items": [
                "Excuse me, is the train station right around the corner from here?",
                "Yes, walk straight across the bridge and turn right at the library.",
            ],
            "exampleWords": ["train", "right", "around", "corner", "bridge", "library"],
            "referenceSentence": "Use a friendly, natural pace as if speaking outdoors.",
        },
    },

    # /s/ library
    {
        "key": "lib-s-sound",
        "target_sound": "/s/",
        "title": "/s/ Sibilant Airflow Control",
        "instructions": "Keep teeth gently closed and direct a narrow stream of air along the center of your tongue.",
        "exercise_type": "SOUND_REPETITION",
        "difficulty": "BEGINNER",
        "level": "SOUND",
        "content": {
            "prompt": "/s/ ... /s/ ... /s/",
            "phonetic": "/s/",
            "items": ["ssss", "s-s-s"],
            "exampleWords": ["sun", "bus", "city"],
            "referenceSentence": "Keep the tip of your tongue behind your teeth, never between them.",
        },
    },
    {
        "key": "lib-s-syllable",
        "target_sound": "/s/",
        "title": "/s/ Syllable Practice",
        "instructions": "Produce crisp initial and final /s/ syllables cleanly.",
        "exercise_type": "SYLLABLE_PRACTICE",
        "difficulty": "INTERMEDIATE",
        "level": "SYLLABLE",
        "content": {
            "prompt": "sa - see - si - so - su",
            "phonetic": "/sɑː siː sɪ soʊ suː/",
            "items": ["sa", "see", "si", "so", "su", "as", "es", "os"],
            "exampleWords": ["sa", "see", "so"],
            "referenceSentence": "Keep airflow focused centrally without lateral hiss.",
        },
    },
    {
        "key": "lib-s-word",
        "target_sound": "/s/",
        "title": "/s/ Word Repetition: Sun, City & Bus",
        "instructions": "Notice both 's' and soft 'c' spellings that produce the true /s/ sound.",
        "exercise_type": "WORD_REPETITION",
        "difficulty": "INTERMEDIATE",
        "level": "WORD",
        "content": {
            "prompt": "Sun, Soap, City, Pencil, Bus",
            "phonetic": "/sʌn/, /soʊp/, /ˈsɪti/, /ˈpɛnsəl/, /bʌs/",
            "items": ["Sun", "Soap", "City", "Bicycle", "Pencil", "Bus"],
            "exampleWords": ["sun", "soap", "city", "pencil", "bus"],
            "referenceSentence": "Keep every /s/ crisp without dropping final sounds.",
        },
    },
    {
        "key": "lib-s-minimal",
        "target_sound": "/s/",
        "title": "Minimal Pairs: /s/ vs. /th/",
        "instructions": "Keep your tongue behind your teeth for /s/ and gently between teeth for /th/.",
        "exercise_type": "MINIMAL_PAIRS",
        "difficulty": "INTERMEDIATE",
        "level": "WORD",
        "content": {
            "prompt": "Sink — Think | Mouse — Mouth | Pass — Path",
            "phonetic": "/sɪŋk/ vs /θɪŋk/",
            "items": ["Sink - Think", "Mouse - Mouth", "Pass - Path", "Sick - Thick"],
            "exampleWords": ["sink", "think", "pass", "path"],
            "referenceSentence": "Think carefully before you pass the path.",
        },
    },
    {
        "key": "lib-s-sentence",
        "target_sound": "/s/",
        "title": "/s/ Sentence Reading Practice",
        "instructions": "Read the sentences smoothly, maintaining clear final and cluster /s/ sounds.",
        "exercise_type": "SENTENCE_READING",
        "difficulty": "ADVANCED",
        "level": "SENTENCE",
        "content": {
            "prompt": "Sam rode his bicycle past six sunny parks in the city.",
            "phonetic": "/sæm ɹoʊd hɪz ˈbaɪsɪkəl pæst sɪks ˈsʌni pɑːɹks ɪn ðə ˈsɪti/",
            "items": [
                "Sam rode his bicycle past six sunny parks in the city.",
                "Several students sat outside listening to classical music.",
            ],
            "exampleWords": ["Sam", "bicycle", "past", "six", "sunny", "city"],
            "referenceSentence": "Sam rode his bicycle past six sunny parks in the city.",
        },
    },
    {
        "key": "lib-s-conversation",
        "target_sound": "/s/",
        "title": "Everyday Conversation: Scheduling an Appointment",
        "instructions": "Practise clear /s/ articulation in a phone scheduling dialogue.",
        "exercise_type": "CONVERSATIONAL_PRACTICE",
        "difficulty": "ADVANCED",
        "level": "CONVERSATION",
        "content": {
            "prompt": "Could I schedule my next speech session for Saturday morning at seven?",
            "phonetic": "Natural conversational cadence",
            "items": [
                "Could I schedule my next speech session for Saturday morning at seven?",
                "Yes, Saturday works well. Please send me a confirmation message.",
            ],
            "exampleWords": ["schedule", "session", "Saturday", "seven", "send", "message"],
            "referenceSentence": "Speak calmly and pause naturally at commas.",
        },
    },

    # /l/ library
    {
        "key": "lib-l-sound",
        "target_sound": "/l/",
        "title": "/l/ Sound Tongue-Tip Lift",
        "instructions": "Lift only the tip of your tongue to the bumpy ridge behind your upper front teeth while voicing smoothly.",
        "exercise_type": "SOUND_REPETITION",
        "difficulty": "BEGINNER",
        "level": "SOUND",
        "content": {
            "prompt": "/l/ ... /l/ ... /l/",
            "phonetic": "/l/",
            "items": ["llll", "la-la-la"],
            "exampleWords": ["light", "leaf", "bell"],
            "referenceSentence": "Keep your jaw relaxed while your tongue tip taps lightly.",
        },
    },
    {
        "key": "lib-l-syllable",
        "target_sound": "/l/",
        "title": "/l/ Syllable Practice",
        "instructions": "Lift your tongue tip cleanly for each syllable and release into the vowel.",
        "exercise_type": "SYLLABLE_PRACTICE",
        "difficulty": "INTERMEDIATE",
        "level": "SYLLABLE",
        "content": {
            "prompt": "la - lee - li - lo - loo",
            "phonetic": "/lɑː liː lɪ loʊ luː/",
            "items": ["la", "lee", "li", "lo", "loo", "al", "el", "ol"],
            "exampleWords": ["la", "lee", "lo"],
            "referenceSentence": "Keep lips neutral so /l/ stays distinct from /w/.",
        },
    },
    {
        "key": "lib-l-word",
        "target_sound": "/l/",
        "title": "/l/ Word Repetition: Light & Dark /l/",
        "instructions": "Pronounce initial, medial, and final /l/ words cleanly with full tongue-tip contact.",
        "exercise_type": "WORD_REPETITION",
        "difficulty": "INTERMEDIATE",
        "level": "WORD",
        "content": {
            "prompt": "Light, Leaf, Yellow, Balloon, Bell",
            "phonetic": "/laɪt/, /liːf/, /ˈjɛloʊ/, /bəˈluːn/, /bɛl/",
            "items": ["Light", "Leaf", "Lemon", "Yellow", "Balloon", "Bell"],
            "exampleWords": ["light", "leaf", "yellow", "balloon", "bell"],
            "referenceSentence": "Ring the little silver bell gently.",
        },
    },
    {
        "key": "lib-l-minimal",
        "target_sound": "/l/",
        "title": "Minimal Pairs: /l/ vs. /r/",
        "instructions": "Tap the ridge behind your front teeth for /l/ and pull the tongue back for /r/.",
        "exercise_type": "MINIMAL_PAIRS",
        "difficulty": "INTERMEDIATE",
        "level": "WORD",
        "content": {
            "prompt": "Light — Right | Lead — Read | Lake — Rake",
            "phonetic": "/laɪt/ vs /ɹaɪt/",
            "items": ["Light - Right", "Lead - Read", "Lake - Rake", "Long - Wrong"],
            "exampleWords": ["light", "right", "lake", "rake"],
            "referenceSentence": "Turn on the light on the right side.",
        },
    },
    {
        "key": "lib-l-sentence",
        "target_sound": "/l/",
        "title": "/l/ Sentence Reading Fluency",
        "instructions": "Maintain smooth voicing and clear tongue-tip elevation throughout the sentence.",
        "exercise_type": "SENTENCE_READING",
        "difficulty": "ADVANCED",
        "level": "SENTENCE",
        "content": {
            "prompt": "Liam placed eleven yellow lemons in a small blue bowl.",
            "phonetic": "/ˈliːəm pleɪst ɪˈlɛvən ˈjɛloʊ ˈlɛmənz ɪn ə smɔːl bluː boʊl/",
            "items": [
                "Liam placed eleven yellow lemons in a small blue bowl.",
                "Lovely lilacs bloomed along the quiet lakeside lane.",
            ],
            "exampleWords": ["Liam", "eleven", "yellow", "lemons", "small", "bowl"],
            "referenceSentence": "Liam placed eleven yellow lemons in a small blue bowl.",
        },
    },
    {
        "key": "lib-l-conversation",
        "target_sound": "/l/",
        "title": "Everyday Conversation: Library Checkout",
        "instructions": "Practise a natural everyday conversation at a public library desk.",
        "exercise_type": "CONVERSATIONAL_PRACTICE",
        "difficulty": "ADVANCED",
        "level": "CONVERSATION",
        "content": {
            "prompt": "Hello, I would like to borrow this travel novel until next Tuesday, please.",
            "phonetic": "Natural conversational cadence",
            "items": [
                "Hello, I would like to borrow this travel novel until next Tuesday, please.",
                "Lovely, I will look up your library card and email your receipt.",
            ],
            "exampleWords": ["hello", "like", "travel", "novel", "until", "library"],
            "referenceSentence": "Keep a friendly, relaxed conversational rhythm.",
        },
    },
]


def seed_database(db: Session) -> dict[str, int]:
    """Idempotently insert initial users, patients, targets, exercises, library, and assignments."""
    counts = {
        "users": 0,
        "patients": 0,
        "targets": 0,
        "exercises": 0,
        "assignments": 0,
        "daily_practice_sets": 0,
    }
    pw_hash = _demo_password_hash()

    # 1. Therapist user
    therapist_id = seed_uuid("user-therapist-rachel")
    therapist = db.get(User, therapist_id)
    if therapist is None:
        therapist = User(
            id=therapist_id,
            name="Dr. Rachel Hayes",
            email="rachel.hayes@speakease.example.com",
            password_hash=pw_hash,
            role="therapist",
            preferences={
                "clinicName": "Metropolitan Speech & Language Clinic",
                "defaultRepetitions": 5,
            },
        )
        db.add(therapist)
        counts["users"] += 1

    # 2. Patients + optional patient user accounts
    patient_specs = [
        {
            "key": "patient-p-1",
            "user_key": "user-patient-emma",
            "name": "Emma Watson",
            "email": "emma.w@example.com",
            "phone": "(555) 234-5678",
            "status": "Active",
            "notes": "Focusing on voiceless sibilants /ʃ/ and /s/, particularly in initial and medial positions.",
            "last_practice_date": datetime(2026, 10, 29, 14, 30, tzinfo=timezone.utc),
        },
        {
            "key": "patient-p-2",
            "user_key": "user-patient-liam",
            "name": "Liam Carter",
            "email": "liam.c@example.com",
            "phone": "(555) 345-6789",
            "status": "Needs Attention",
            "notes": "Working on /r/ blends and multisyllabic sentence rhythm. Missed practice 2 days in a row.",
            "last_practice_date": datetime(2026, 10, 25, 11, 15, tzinfo=timezone.utc),
        },
        {
            "key": "patient-p-3",
            "user_key": "user-patient-sophia",
            "name": "Sophia Martinez",
            "email": "sophia.m@example.com",
            "phone": "(555) 456-7890",
            "status": "Active",
            "notes": "Practicing conversational everyday phrases and dental fricative /θ/ (three, thank you).",
            "last_practice_date": datetime(2026, 10, 29, 18, 0, tzinfo=timezone.utc),
        },
        {
            "key": "patient-p-4",
            "user_key": "user-patient-noah",
            "name": "Noah Brooks",
            "email": "noah.b@example.com",
            "phone": "(555) 567-8901",
            "status": "New",
            "notes": "Initial evaluation completed. Primary focus on syllable pacing and phrase transitions.",
            "last_practice_date": None,
        },
    ]

    patient_ids: dict[str, uuid.UUID] = {}
    for spec in patient_specs:
        u_id = seed_uuid(spec["user_key"])
        if db.get(User, u_id) is None:
            db.add(
                User(
                    id=u_id,
                    name=spec["name"],
                    email=spec["email"],
                    password_hash=pw_hash,
                    role="patient",
                    preferences={},
                )
            )
            counts["users"] += 1

        p_id = seed_uuid(spec["key"])
        patient_ids[spec["key"]] = p_id
        if db.get(Patient, p_id) is None:
            db.add(
                Patient(
                    id=p_id,
                    therapist_id=therapist_id,
                    user_id=u_id,
                    name=spec["name"],
                    email=spec["email"],
                    phone=spec["phone"],
                    status=spec["status"],
                    notes=spec["notes"],
                    last_practice_date=spec["last_practice_date"],
                    is_archived=False,
                )
            )
            counts["patients"] += 1

    db.flush()

    # 3. Initial Targets
    target_specs = [
        {
            "key": "target-t-1",
            "patient_key": "patient-p-1",
            "target_type": "SOUND",
            "target_value": "/ʃ/",
            "difficulty": "Beginner",
            "examples": ["ship", "shoe", "ocean", "wash"],
            "description": "Voiceless palato-alveolar fricative. Round lips slightly, teeth close together, air pushed smoothly.",
            "notes": "Check for lateral air emission.",
        },
        {
            "key": "target-t-2",
            "patient_key": "patient-p-1",
            "target_type": "WORD",
            "target_value": "ship",
            "difficulty": "Beginner",
            "examples": ["shine", "shore", "shape"],
            "description": "Target word featuring initial /ʃ/ followed by short /ɪ/.",
            "related_phrases": "the blue ship, watch the ship",
            "notes": "Encourage patient to hold the initial sound for 1 second before releasing.",
        },
        {
            "key": "target-t-3",
            "patient_key": "patient-p-1",
            "target_type": "PHRASE",
            "target_value": "shiny blue ship",
            "difficulty": "Intermediate",
            "examples": ["shiny shoes", "fresh ocean breeze"],
            "description": "Short phrase articulation target.",
            "related_phrases": "sail the shiny blue ship",
            "notes": "Focus on smooth transition between words without stopping between 'blue' and 'ship'.",
        },
        {
            "key": "target-t-4",
            "patient_key": "patient-p-2",
            "target_type": "SOUND",
            "target_value": "/r/",
            "difficulty": "Intermediate",
            "examples": ["red", "rabbit", "car", "mirror"],
            "description": "Voiced alveolar approximant. Tongue tip curled back or bunched, sides touching upper molars.",
            "notes": "Patient tends to substitute /w/. Remind about tense tongue sides.",
        },
        {
            "key": "target-t-5",
            "patient_key": "patient-p-3",
            "target_type": "SOUND",
            "target_value": "/θ/",
            "difficulty": "Beginner",
            "examples": ["three", "think", "bath", "author"],
            "description": "Voiceless dental fricative. Tongue tip gently placed between upper and lower front teeth.",
            "notes": "Visual placement in mirror recommended.",
        },
        {
            "key": "target-t-6",
            "patient_key": "patient-p-3",
            "target_type": "EVERYDAY USE",
            "target_value": "Ordering a drink at a café",
            "difficulty": "Intermediate",
            "examples": ['"May I have three cups of tea, please?"', '"Thank you very much."'],
            "description": "Everyday conversational interaction.",
            "context": "Coffee shop counter interaction with greeting, request, and polite closing.",
            "notes": "Encourage natural conversational volume and natural cadence.",
        },
    ]

    target_ids: dict[str, uuid.UUID] = {}
    for spec in target_specs:
        t_id = seed_uuid(spec["key"])
        target_ids[spec["key"]] = t_id
        if db.get(Target, t_id) is None:
            db.add(
                Target(
                    id=t_id,
                    patient_id=patient_ids[spec["patient_key"]],
                    target_type=spec["target_type"],
                    target_value=spec["target_value"],
                    language="English (US)",
                    difficulty=spec["difficulty"],
                    description=spec["description"],
                    examples=spec["examples"],
                    related_phrases=spec.get("related_phrases", ""),
                    context=spec.get("context", ""),
                    notes=spec.get("notes", ""),
                )
            )
            counts["targets"] += 1

    db.flush()

    # 4. Seed Reusable Exercise Library
    now = datetime.now(timezone.utc)
    for item in LIBRARY_EXERCISES:
        ex_id = seed_uuid(item["key"])
        if db.get(Exercise, ex_id) is None:
            db.add(
                Exercise(
                    id=ex_id,
                    target_id=None,
                    created_by_user_id=therapist_id,
                    target_sound=item["target_sound"],
                    title=item["title"],
                    instructions=item["instructions"],
                    exercise_type=item["exercise_type"],
                    difficulty=item["difficulty"],
                    level=item["level"],
                    content=item["content"],
                    generation_source="SEED",
                    status="APPROVED",
                    is_library=True,
                    approved_by_user_id=therapist_id,
                    approved_at=now,
                )
            )
            counts["exercises"] += 1

    # 5. Initial target-linked exercises (for Emma & Sophia's seeded workflow)
    initial_exercises = [
        {
            "key": "ex-1",
            "target_key": "target-t-1",
            "target_sound": "/sh/",
            "title": "Focus Articulation: /ʃ/ Isolation & Syllables",
            "instructions": 'Round your lips softly as if making a "shh" sound. Exhale smoothly without using vocal cords.',
            "exercise_type": "SOUND_REPETITION",
            "difficulty": "BEGINNER",
            "level": "SOUND",
            "content": {
                "prompt": "/ʃ/ ... /ʃ/ ... /ʃ/",
                "phonetic": "/ʃ/",
                "items": ["shhh", "sha", "she", "sho"],
                "exampleWords": ["sha", "she", "sho"],
                "referenceSentence": "Gently hold the sound: shhhhh.",
            },
            "status": "ASSIGNED",
        },
        {
            "key": "ex-2",
            "target_key": "target-t-2",
            "target_sound": "/sh/",
            "title": 'Word Mastery: "Ship"',
            "instructions": 'Listen to the prompt audio, then pronounce the word clearly. Pay attention to the starting "sh" sound.',
            "exercise_type": "WORD_REPETITION",
            "difficulty": "BEGINNER",
            "level": "WORD",
            "content": {
                "prompt": "Ship",
                "phonetic": "/ʃɪp/",
                "items": ["ship", "shin", "shop"],
                "exampleWords": ["ship", "shin", "shop"],
                "referenceSentence": "The large ship entered the harbor.",
            },
            "status": "ASSIGNED",
        },
        {
            "key": "ex-3",
            "target_key": "target-t-3",
            "target_sound": "/sh/",
            "title": 'Phrase Fluency: "Shiny blue ship"',
            "instructions": "Say the complete phrase with smooth breath support. Avoid stopping between words.",
            "exercise_type": "SENTENCE_READING",
            "difficulty": "INTERMEDIATE",
            "level": "PHRASE",
            "content": {
                "prompt": "Shiny blue ship",
                "phonetic": "/ˈʃaɪni bluː ʃɪp/",
                "items": ["shiny blue ship", "We sailed the shiny blue ship across the bay."],
                "exampleWords": ["shiny", "blue", "ship"],
                "referenceSentence": "We sailed the shiny blue ship across the bay.",
            },
            "status": "APPROVED",
        },
        {
            "key": "ex-4",
            "target_key": "target-t-1",
            "target_sound": "/sh/",
            "title": "Minimal Contrast: Sip vs. Ship",
            "instructions": "Listen to the difference between /s/ and /ʃ/. Focus on moving tongue back for the second word.",
            "exercise_type": "MINIMAL_PAIRS",
            "difficulty": "INTERMEDIATE",
            "level": "WORD",
            "content": {
                "prompt": "Sip — Ship",
                "phonetic": "/sɪp/ vs /ʃɪp/",
                "items": ["sip", "ship", "seat", "sheet"],
                "exampleWords": ["sip", "ship", "seat", "sheet"],
                "referenceSentence": "Take a sip, then watch the ship.",
            },
            "status": "DRAFT",
        },
        {
            "key": "ex-5",
            "target_key": "target-t-5",
            "target_sound": "/th/",
            "title": 'Dental Articulation: "Three"',
            "instructions": 'Place tongue tip gently between your teeth and whisper /θ/, then transition to "ree".',
            "exercise_type": "WORD_REPETITION",
            "difficulty": "BEGINNER",
            "level": "WORD",
            "content": {
                "prompt": "Three",
                "phonetic": "/θriː/",
                "items": ["three", "thirty", "thank"],
                "exampleWords": ["three", "thirty", "thank"],
                "referenceSentence": "There are three cups on the table.",
            },
            "status": "ASSIGNED",
        },
        {
            "key": "ex-6",
            "target_key": "target-t-6",
            "target_sound": "/th/",
            "title": "Everyday Dialogue: Ordering at Café",
            "instructions": "Practise speaking as if ordering from the barista. Use clear articulation on numbers and greetings.",
            "exercise_type": "CONVERSATIONAL_PRACTICE",
            "difficulty": "INTERMEDIATE",
            "level": "CONVERSATION",
            "content": {
                "prompt": "Hello, may I please have three cups of herbal tea? Thank you!",
                "phonetic": "Natural conversational pace",
                "items": ["Hello, may I please have three cups of herbal tea? Thank you!"],
                "exampleWords": ["three", "thank you", "please", "tea"],
                "referenceSentence": "Speak naturally with polite and clear expression.",
            },
            "status": "ASSIGNED",
        },
    ]

    ex_ids: dict[str, uuid.UUID] = {}
    for item in initial_exercises:
        ex_id = seed_uuid(item["key"])
        ex_ids[item["key"]] = ex_id
        if db.get(Exercise, ex_id) is None:
            approved_at = now if item["status"] in ("APPROVED", "ASSIGNED") else None
            approved_by = therapist_id if approved_at else None
            db.add(
                Exercise(
                    id=ex_id,
                    target_id=target_ids[item["target_key"]],
                    created_by_user_id=therapist_id,
                    target_sound=item["target_sound"],
                    title=item["title"],
                    instructions=item["instructions"],
                    exercise_type=item["exercise_type"],
                    difficulty=item["difficulty"],
                    level=item["level"],
                    content=item["content"],
                    generation_source="SEED",
                    status=item["status"],
                    is_library=False,
                    approved_by_user_id=approved_by,
                    approved_at=approved_at,
                )
            )
            counts["exercises"] += 1

    db.flush()

    # 6. Initial Assignments
    assignment_specs = [
        {
            "key": "as-1",
            "patient_key": "patient-p-1",
            "ex_key": "ex-1",
            "repetitions": 5,
            "completed_repetitions": 5,
            "status": "COMPLETED",
            "due_days": 5,
        },
        {
            "key": "as-2",
            "patient_key": "patient-p-1",
            "ex_key": "ex-2",
            "repetitions": 5,
            "completed_repetitions": 3,
            "status": "IN_PROGRESS",
            "due_days": 7,
        },
        {
            "key": "as-3",
            "patient_key": "patient-p-3",
            "ex_key": "ex-5",
            "repetitions": 4,
            "completed_repetitions": 4,
            "status": "COMPLETED",
            "due_days": 5,
        },
        {
            "key": "as-4",
            "patient_key": "patient-p-3",
            "ex_key": "ex-6",
            "repetitions": 3,
            "completed_repetitions": 1,
            "status": "IN_PROGRESS",
            "due_days": 7,
        },
    ]

    as_ids: dict[str, uuid.UUID] = {}
    for spec in assignment_specs:
        a_id = seed_uuid(spec["key"])
        as_ids[spec["key"]] = a_id
        if db.get(Assignment, a_id) is None:
            db.add(
                Assignment(
                    id=a_id,
                    patient_id=patient_ids[spec["patient_key"]],
                    exercise_id=ex_ids[spec["ex_key"]],
                    assigned_by_user_id=therapist_id,
                    assigned_at=now - timedelta(days=2),
                    due_date=now + timedelta(days=spec["due_days"]),
                    repetitions=spec["repetitions"],
                    completed_repetitions=spec["completed_repetitions"],
                    status=spec["status"],
                )
            )
            counts["assignments"] += 1

    db.flush()

    # 7. Initial Daily Practice Set for Emma Watson
    dps_id = seed_uuid("daily-practice-emma-initial")
    if db.get(DailyPracticeSet, dps_id) is None:
        dps = DailyPracticeSet(
            id=dps_id,
            patient_id=patient_ids["patient-p-1"],
            practice_date=date.today(),
            title="Today's Speech Practice",
            status="ACTIVE",
            created_by_user_id=therapist_id,
        )
        db.add(dps)
        db.flush()
        db.add(
            DailyPracticeItem(
                id=seed_uuid("daily-item-emma-1"),
                practice_set_id=dps_id,
                exercise_id=ex_ids["ex-2"],
                assignment_id=as_ids["as-2"],
                order_index=0,
                target_repetitions=5,
                completed_repetitions=3,
                status="IN_PROGRESS",
            )
        )
        db.add(
            DailyPracticeItem(
                id=seed_uuid("daily-item-emma-2"),
                practice_set_id=dps_id,
                exercise_id=seed_uuid("lib-sh-word"),
                assignment_id=None,
                order_index=1,
                target_repetitions=3,
                completed_repetitions=0,
                status="PENDING",
            )
        )
        counts["daily_practice_sets"] += 1

    db.commit()
    return counts

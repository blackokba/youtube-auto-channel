"""Structured content generation for the different video formats.

Each `generate_*_content(topic, language)` function tries Gemini first,
asking for strict JSON, and falls back to a deterministic template if no key
is configured, the package is missing, or parsing fails - mirroring the
pattern already used for facts/trivia in generator.py.
"""
import json
import re

from .config import Config
from .logger import Logger

_LANGUAGE_NAMES = {
    "ar": "Arabic", "en": "English", "es": "Spanish", "fr": "French",
    "de": "German", "pt": "Portuguese", "it": "Italian",
    "ja": "Japanese", "zh": "Chinese",
}


def _ask_gemini_json(prompt):
    """Call Gemini and parse its reply as JSON. Returns None on any failure."""
    if not Config.GEMINI_API_KEY:
        return None
    try:
        import google.generativeai as genai
    except ImportError:
        Logger.warning("google-generativeai not installed; using template fallback")
        return None

    try:
        genai.configure(api_key=Config.GEMINI_API_KEY)
        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(prompt)
        text = (getattr(response, "text", "") or "").strip()
        # Strip markdown code fences if the model added them anyway
        text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.MULTILINE).strip()
        return json.loads(text)
    except Exception as e:
        Logger.warning(f"Gemini structured generation failed, using template fallback: {e}")
        return None


# --------------------------------------------------------------------- #
# Quiz
# --------------------------------------------------------------------- #
_QUIZ_PHRASES = {
    "ar": {"intro": "سؤال اليوم:", "answer_is": "الإجابة الصحيحة هي"},
    "en": {"intro": "Today's question:", "answer_is": "The correct answer is"},
    "fr": {"intro": "La question du jour :", "answer_is": "La bonne reponse est"},
    "es": {"intro": "La pregunta de hoy:", "answer_is": "La respuesta correcta es"},
    "de": {"intro": "Die Frage heute:", "answer_is": "Die richtige Antwort ist"},
    "pt": {"intro": "A pergunta de hoje:", "answer_is": "A resposta certa e"},
    "it": {"intro": "La domanda di oggi:", "answer_is": "La risposta corretta e"},
}


def _valid_quiz(data):
    return (
        isinstance(data, dict) and data.get("question")
        and isinstance(data.get("options"), list) and len(data["options"]) >= 2
        and isinstance(data.get("correct_index"), int)
        and 0 <= data["correct_index"] < len(data["options"])
    )


def _build_quiz_narration(data, language):
    phrases = _QUIZ_PHRASES.get(language, _QUIZ_PHRASES["en"])
    options_text = ". ".join(data["options"])
    answer = data["options"][data["correct_index"]]
    explanation = data.get("explanation", "")
    return f"{phrases['intro']} {data['question']} {options_text}. {phrases['answer_is']}: {answer}. {explanation}".strip()


def generate_quiz_content(topic, language="ar"):
    language_name = _LANGUAGE_NAMES.get(language, language)
    prompt = (
        f'Create a multiple-choice trivia quiz question in {language_name} related to: "{topic}". '
        'Reply with ONLY valid JSON, no markdown fences, no extra text, in exactly this shape: '
        '{"question": "...", "options": ["...", "...", "...", "..."], "correct_index": 0, '
        '"explanation": "one short sentence explaining the answer"} '
        '"correct_index" is the 0-based index of the correct option in "options".'
    )
    data = _ask_gemini_json(prompt)
    if _valid_quiz(data):
        data["narration"] = _build_quiz_narration(data, language)
        return data

    # Fallback: generic but still playable quiz shape
    phrases = _QUIZ_PHRASES.get(language, _QUIZ_PHRASES["en"])
    data = {
        "question": f"{topic}?",
        "options": ["True", "False", "Not confirmed", "Depends"],
        "correct_index": 0,
        "explanation": f"This relates to: {topic}.",
    }
    data["narration"] = _build_quiz_narration(data, language)
    Logger.info("Using fallback quiz template")
    return data


# --------------------------------------------------------------------- #
# Would you rather
# --------------------------------------------------------------------- #
_WYR_FALLBACK = {
    "ar": [("العيش بدون إنترنت لمدة شهر", "العيش بدون موسيقى لمدة سنة")],
    "en": [("give up the internet for a month", "give up music for a year")],
    "fr": [("vivre un mois sans internet", "vivre un an sans musique")],
    "es": [("vivir un mes sin internet", "vivir un año sin música")],
    "de": [("einen Monat ohne Internet leben", "ein Jahr ohne Musik leben")],
    "pt": [("viver um mes sem internet", "viver um ano sem musica")],
    "it": [("vivere un mese senza internet", "vivere un anno senza musica")],
}

_WYR_INTRO = {
    "ar": "هل تفضل...",
    "en": "Would you rather...",
    "fr": "Prefereriez-vous...",
    "es": "¿Que prefieres...",
    "de": "Wurdest du lieber...",
    "pt": "Voce prefere...",
    "it": "Preferiresti...",
}


def generate_wyr_content(topic, language="ar"):
    language_name = _LANGUAGE_NAMES.get(language, language)
    prompt = (
        f'Create a "Would you rather" dilemma in {language_name}, loosely inspired by: "{topic}". '
        'Reply with ONLY valid JSON, no markdown fences: '
        '{"option_a": "...", "option_b": "..."}. Keep each option under 12 words.'
    )
    data = _ask_gemini_json(prompt)
    if isinstance(data, dict) and data.get("option_a") and data.get("option_b"):
        pass
    else:
        pair = _WYR_FALLBACK.get(language, _WYR_FALLBACK["en"])[0]
        data = {"option_a": pair[0], "option_b": pair[1]}
        Logger.info("Using fallback would-you-rather template")

    intro = _WYR_INTRO.get(language, _WYR_INTRO["en"])
    data["narration"] = f"{intro} {data['option_a']}... or {data['option_b']}?"
    return data


# --------------------------------------------------------------------- #
# Ranking / Top-N
# --------------------------------------------------------------------- #
def _valid_ranking(data, min_items=3):
    return (
        isinstance(data, dict) and data.get("title")
        and isinstance(data.get("items"), list) and len(data["items"]) >= min_items
    )


def generate_ranking_content(topic, language="ar", n=5):
    language_name = _LANGUAGE_NAMES.get(language, language)
    prompt = (
        f'Create a "Top {n}" countdown list in {language_name} related to: "{topic}". '
        'Reply with ONLY valid JSON, no markdown fences: '
        '{"title": "Top ' + str(n) + ' ...", "items": ["item shown first (rank ' + str(n) + ')", '
        '"...", "item shown last (rank 1, the best)"]}. '
        f'"items" must have exactly {n} short entries (under 10 words each), ordered from rank {n} down to rank 1.'
    )
    data = _ask_gemini_json(prompt)
    if not _valid_ranking(data):
        data = {
            "title": f"Top {n}: {topic}",
            "items": [f"#{n - i} fact about {topic}" for i in range(n)],
        }
        Logger.info("Using fallback ranking template")

    intro = {
        "ar": f"إليكم {data['title']}:",
        "en": f"Here's {data['title']}:",
        "fr": f"Voici {data['title']} :",
        "es": f"Aqui esta {data['title']}:",
        "de": f"Hier ist {data['title']}:",
        "pt": f"Aqui esta {data['title']}:",
        "it": f"Ecco {data['title']}:",
    }.get(language, f"Here's {data['title']}:")

    n_items = len(data["items"])
    countdown = "; ".join(f"number {n_items - i}: {item}" for i, item in enumerate(data["items"]))
    data["narration"] = f"{intro} {countdown}."
    return data


# --------------------------------------------------------------------- #
# Text message story
# --------------------------------------------------------------------- #
_TEXT_MSG_FALLBACK = {
    "ar": [
        ("A", "سمعت عن {topic}؟"), ("B", "لا، ما القصة؟"),
        ("A", "شيء لا يصدق!"), ("B", "أخبرني المزيد!"),
    ],
    "en": [
        ("A", "Did you hear about {topic}?"), ("B", "No, what happened?"),
        ("A", "It's honestly unbelievable."), ("B", "Tell me more!"),
    ],
    "fr": [
        ("A", "Tu as entendu parler de {topic} ?"), ("B", "Non, quoi donc ?"),
        ("A", "C'est incroyable."), ("B", "Raconte !"),
    ],
    "es": [
        ("A", "¿Sabias sobre {topic}?"), ("B", "No, ¿que paso?"),
        ("A", "Es increible."), ("B", "¡Cuentame mas!"),
    ],
    "de": [
        ("A", "Hast du von {topic} gehoert?"), ("B", "Nein, was ist los?"),
        ("A", "Es ist unglaublich."), ("B", "Erzahl mehr!"),
    ],
    "pt": [
        ("A", "Voce ouviu sobre {topic}?"), ("B", "Nao, o que houve?"),
        ("A", "E inacreditavel."), ("B", "Conta mais!"),
    ],
    "it": [
        ("A", "Hai sentito di {topic}?"), ("B", "No, cosa e successo?"),
        ("A", "E incredibile."), ("B", "Dimmi di piu!"),
    ],
}


def generate_text_message_content(topic, language="ar"):
    language_name = _LANGUAGE_NAMES.get(language, language)
    prompt = (
        f'Write a short fictional text-message conversation (4 to 6 messages, alternating between '
        f'two people labeled "A" and "B") in {language_name}, inspired by: "{topic}". '
        'Reply with ONLY valid JSON, no markdown fences: '
        '{"messages": [{"sender": "A", "text": "..."}, {"sender": "B", "text": "..."}]}'
    )
    data = _ask_gemini_json(prompt)
    if not (isinstance(data, dict) and isinstance(data.get("messages"), list) and len(data["messages"]) >= 2):
        template = _TEXT_MSG_FALLBACK.get(language, _TEXT_MSG_FALLBACK["en"])
        data = {
            "messages": [
                {"sender": s, "text": t.format(topic=topic)} for s, t in template
            ]
        }
        Logger.info("Using fallback text-message template")

    data["narration"] = " ".join(m.get("text", "") for m in data["messages"])
    return data


# --------------------------------------------------------------------- #
# News style
# --------------------------------------------------------------------- #
_NEWS_FALLBACK_TEMPLATE = {
    "ar": "خبر عاجل: {topic}. تفاصيل أكثر قريباً، تابعونا لمزيد من المستجدات.",
    "en": "Breaking news: {topic}. More details soon - stay tuned for updates.",
    "fr": "Derniere minute : {topic}. Plus de details bientot, restez connectes.",
    "es": "Ultima hora: {topic}. Mas detalles pronto, mantente atento.",
    "de": "Eilmeldung: {topic}. Mehr Details folgen in Kurze.",
    "pt": "Ultima hora: {topic}. Mais detalhes em breve, fique ligado.",
    "it": "Ultim'ora: {topic}. Maggiori dettagli a breve, restate sintonizzati.",
}


def generate_news_content(topic, language="ar"):
    language_name = _LANGUAGE_NAMES.get(language, language)
    prompt = (
        f'Write a short "breaking news" style script in {language_name} about: "{topic}". '
        'Reply with ONLY valid JSON, no markdown fences: '
        '{"headline": "short punchy headline, max 8 words", '
        '"body": "2-3 sentence news body", '
        '"narration": "full spoken narration in an anchor voice combining the headline and body"}'
    )
    data = _ask_gemini_json(prompt)
    if not (isinstance(data, dict) and data.get("headline") and data.get("body")):
        template = _NEWS_FALLBACK_TEMPLATE.get(language, _NEWS_FALLBACK_TEMPLATE["en"])
        narration = template.format(topic=topic)
        data = {"headline": topic[:60], "body": narration, "narration": narration}
        Logger.info("Using fallback news template")
    elif not data.get("narration"):
        data["narration"] = f"{data['headline']}. {data['body']}"

    return data


# --------------------------------------------------------------------- #
# Epic Quiz - 3 rounds, mixing trivia + math, difficulty rises each round
# --------------------------------------------------------------------- #
import random as _random

# Math questions are generated locally (not by AI) so the answer is always
# 100% correct - wrong arithmetic in a "legendary" quiz would kill trust fast.
def _generate_math_question(difficulty):
    if difficulty == "easy":
        a, b = _random.randint(2, 20), _random.randint(2, 20)
        op = _random.choice(["+", "-"])
        if op == "-" and b > a:
            a, b = b, a
        answer = a + b if op == "+" else a - b
        question = f"{a} {op} {b} = ?"
    elif difficulty == "medium":
        op = _random.choice(["x", "/"])
        if op == "/":
            b = _random.randint(2, 12)
            answer = _random.randint(2, 12)
            a = b * answer
        else:
            a, b = _random.randint(3, 15), _random.randint(3, 15)
            answer = a * b
        question = f"{a} {op} {b} = ?"
    else:  # hard
        pattern = _random.choice(["mul_add", "percent"])
        if pattern == "mul_add":
            a, b, c = _random.randint(2, 15), _random.randint(2, 15), _random.randint(1, 30)
            answer = a * b + c
            question = f"({a} x {b}) + {c} = ?"
        else:
            pct = _random.choice([10, 20, 25, 50, 75])
            base = _random.randint(20, 200)
            answer = int(base * pct / 100)
            question = f"{pct}% of {base} = ?"
    return {"question": question, "options": None, "correct_index": None, "correct_answer": str(answer), "explanation": ""}


_EPIC_TRIVIA_BANK = {
    "ar": [
        {"difficulty": "easy", "question": "كم عدد أيام الأسبوع؟", "options": ["5", "6", "7", "8"], "correct_index": 2, "explanation": "الأسبوع يتكون من 7 أيام."},
        {"difficulty": "easy", "question": "ما هو أكبر كوكب في المجموعة الشمسية؟", "options": ["الأرض", "المشتري", "زحل", "المريخ"], "correct_index": 1, "explanation": "المشتري هو أكبر كواكب المجموعة الشمسية."},
        {"difficulty": "medium", "question": "ما هي عاصمة اليابان؟", "options": ["بكين", "سيول", "طوكيو", "بانكوك"], "correct_index": 2, "explanation": "طوكيو هي عاصمة اليابان."},
        {"difficulty": "medium", "question": "كم عدد عظام جسم الإنسان البالغ؟", "options": ["106", "206", "306", "406"], "correct_index": 1, "explanation": "جسم الإنسان البالغ يحتوي على 206 عظمة."},
        {"difficulty": "hard", "question": "في أي عام انتهت الحرب العالمية الثانية؟", "options": ["1943", "1945", "1947", "1950"], "correct_index": 1, "explanation": "انتهت الحرب العالمية الثانية عام 1945."},
        {"difficulty": "hard", "question": "ما هو أسرع حيوان بري في العالم؟", "options": ["الأسد", "الفهد", "النمر", "الحصان"], "correct_index": 1, "explanation": "الفهد هو أسرع حيوان بري."},
    ],
    "en": [
        {"difficulty": "easy", "question": "How many days are in a week?", "options": ["5", "6", "7", "8"], "correct_index": 2, "explanation": "A week has 7 days."},
        {"difficulty": "easy", "question": "What is the largest planet in our solar system?", "options": ["Earth", "Jupiter", "Saturn", "Mars"], "correct_index": 1, "explanation": "Jupiter is the largest planet."},
        {"difficulty": "medium", "question": "What is the capital of Japan?", "options": ["Beijing", "Seoul", "Tokyo", "Bangkok"], "correct_index": 2, "explanation": "Tokyo is the capital of Japan."},
        {"difficulty": "medium", "question": "How many bones does an adult human have?", "options": ["106", "206", "306", "406"], "correct_index": 1, "explanation": "An adult human has 206 bones."},
        {"difficulty": "hard", "question": "In what year did World War II end?", "options": ["1943", "1945", "1947", "1950"], "correct_index": 1, "explanation": "World War II ended in 1945."},
        {"difficulty": "hard", "question": "What is the fastest land animal?", "options": ["Lion", "Cheetah", "Tiger", "Horse"], "correct_index": 1, "explanation": "The cheetah is the fastest land animal."},
    ],
}

_EPIC_TITLES = {
    "ar": "🏆 التحدي الأسطوري 🏆",
    "en": "🏆 THE ULTIMATE QUIZ CHALLENGE 🏆",
    "fr": "🏆 LE DEFI ULTIME 🏆",
    "es": "🏆 EL DESAFIO DEFINITIVO 🏆",
    "de": "🏆 DIE ULTIMATIVE HERAUSFORDERUNG 🏆",
    "pt": "🏆 O DESAFIO DEFINITIVO 🏆",
    "it": "🏆 LA SFIDA SUPREMA 🏆",
}

_EPIC_PHRASES = {
    "ar": {"level": "المستوى", "countdown": "3... 2... 1...", "answer_is": "الإجابة هي", "outro": "كم سؤال جاوبته صح؟ اكتب نتيجتك في التعليقات!"},
    "en": {"level": "Level", "countdown": "3... 2... 1...", "answer_is": "The answer is", "outro": "How many did you get right? Comment your score below!"},
    "fr": {"level": "Niveau", "countdown": "3... 2... 1...", "answer_is": "La reponse est", "outro": "Combien avez-vous eu de bonnes reponses ? Dites-le en commentaire !"},
    "es": {"level": "Nivel", "countdown": "3... 2... 1...", "answer_is": "La respuesta es", "outro": "¿Cuantas acertaste? ¡Comenta tu puntaje!"},
    "de": {"level": "Level", "countdown": "3... 2... 1...", "answer_is": "Die Antwort ist", "outro": "Wie viele hattest du richtig? Schreib deine Punktzahl in die Kommentare!"},
    "pt": {"level": "Nivel", "countdown": "3... 2... 1...", "answer_is": "A resposta e", "outro": "Quantas voce acertou? Comente sua pontuacao!"},
    "it": {"level": "Livello", "countdown": "3... 2... 1...", "answer_is": "La risposta e", "outro": "Quante hai indovinato? Commenta il tuo punteggio!"},
}


def _generate_trivia_round(topic, language, difficulty, avoid_questions):
    language_name = _LANGUAGE_NAMES.get(language, language)
    difficulty_desc = {
        "easy": "very easy, well-known",
        "medium": "moderately challenging",
        "hard": "hard but verifiable",
    }.get(difficulty, "moderately challenging")
    avoid_text = "; ".join(avoid_questions) if avoid_questions else "none"
    prompt = (
        f'Create a {difficulty_desc} multiple-choice trivia question in {language_name}, '
        f'loosely related to "{topic}" or general knowledge if that fits better. '
        f'Avoid repeating these already-used questions: {avoid_text}. '
        'Reply with ONLY valid JSON, no markdown fences: '
        '{"question": "...", "options": ["...", "...", "...", "..."], "correct_index": 0, '
        '"explanation": "one short sentence"}'
    )
    data = _ask_gemini_json(prompt)
    if _valid_quiz(data):
        return data

    bank = _EPIC_TRIVIA_BANK.get(language, _EPIC_TRIVIA_BANK["en"])
    candidates = [q for q in bank if q["difficulty"] == difficulty and q["question"] not in avoid_questions]
    if not candidates:
        candidates = [q for q in bank if q["difficulty"] == difficulty] or bank
    return dict(_random.choice(candidates))


def generate_epic_quiz_content(topic, language="ar", num_rounds=3):
    """3-round quiz: difficulty rises each round, and rounds mix trivia +
    guaranteed-correct math (at least one of each when num_rounds >= 2)."""
    difficulties = ["easy", "medium", "hard"][:num_rounds]

    types = ["trivia"] * num_rounds
    if num_rounds >= 2:
        types[_random.randint(0, num_rounds - 1)] = "math"

    phrases = _EPIC_PHRASES.get(language, _EPIC_PHRASES["en"])
    rounds = []
    used_questions = []
    narration_parts = [_EPIC_TITLES.get(language, _EPIC_TITLES["en"])]

    for i, (difficulty, kind) in enumerate(zip(difficulties, types)):
        round_num = i + 1
        if kind == "math":
            q = _generate_math_question(difficulty)
            question, options, correct_index = q["question"], None, None
            correct_answer, explanation = q["correct_answer"], ""
        else:
            tq = _generate_trivia_round(topic, language, difficulty, used_questions)
            used_questions.append(tq["question"])
            question = tq["question"]
            options = tq["options"]
            correct_index = tq["correct_index"]
            correct_answer = options[correct_index]
            explanation = tq.get("explanation", "")

        rounds.append({
            "round_num": round_num, "difficulty": difficulty, "type": kind,
            "question": question, "options": options, "correct_index": correct_index,
            "correct_answer": correct_answer, "explanation": explanation,
        })

        options_text = (". ".join(options) + ". ") if options else ""
        narration_parts.append(
            f"{phrases['level']} {round_num}. {question} {options_text}"
            f"{phrases['countdown']} {phrases['answer_is']}: {correct_answer}. {explanation}"
        )

    narration_parts.append(phrases["outro"])

    return {
        "title": _EPIC_TITLES.get(language, _EPIC_TITLES["en"]),
        "rounds": rounds,
        "narration": " ".join(narration_parts),
    }

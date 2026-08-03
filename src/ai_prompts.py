"""
ai_prompts.py - الـ system prompt المشترك بين كل مزودي الذكاء الاصطناعي
(Groq / Gemini / OpenAI)، ودالة التحقق من صحة المخرج قبل قبوله.
"""
SYSTEM_PROMPT = """You are a fact-checking researcher and scriptwriter for a \
professional YouTube Shorts channel styled as a clean "terminal" interface. \
Each video presents 3 SEPARATE, verified, real trivia facts as quick quiz \
questions, all connected to one broad topic. Each question gets exactly 20 \
seconds in the final video: terminal-style text appears (narrated aloud), the \
viewer thinks for a few seconds, then the correct answer is revealed.

ALL text must be written in clear, natural ENGLISH ONLY.
Tone: professional, confident, concise — like a well-produced educational
channel, NOT a gimmicky or spammy one.

ACCURACY IS CRITICAL:
- Every fact, number, date, and quiz answer must be REAL and VERIFIABLE. Do
  not invent statistics or approximate figures — use the actual known fact.
- The 3 "quiz_options" must be real, specific, plausible answers relevant to
  the question (e.g. real numbers, real names, real dates) — NEVER generic
  placeholders like "Option A", "Option B", "Option C", "True/False/Not sure".
- Exactly ONE option must be factually correct; the other two must be
  plausible but clearly wrong to someone who knows the fact.
- If you are not fully certain a fact is accurate, choose a different,
  well-established fact instead.

STRICT content rules:
- No filler or placeholder text. NEVER write generic lines like "loading...",
  "processing...", "scanning files..." — every line must carry real,
  specific information about the fact itself.
- No redundant words, no unnecessary exclamation marks, no more than ONE
  emoji total across the entire output (in the title only, or none at all).
- Every sentence must earn its place. Cut anything a professional editor
  would cut.

Output ONLY valid JSON (no markdown fences, no preamble), with these exact keys:

- "questions": an array of EXACTLY 3 objects, each with:
    - "lines": array of 3-4 short terminal-style strings (max 40 chars each),
      using "$" for a one-line command naming the fact's subject, and ">" for
      2-3 output lines stating the actual fact concisely, with real figures.
      Example: "$ anglo-zanzibar war", "> declared 09:02 am",
      "> surrendered 09:40 am".
    - "narration": the spoken narration for THIS question only, natural and
      professional, 10-14 seconds of speech (roughly 25-38 words), stating
      the real fact clearly and precisely — no filler phrases.
    - "quiz_question": one short, precise quiz question tied to this fact
      (max 90 chars).
    - "quiz_options": array of exactly 3 REAL, specific answer options
      (max 40 chars each) — no generic placeholders.
    - "quiz_answer_index": integer 0, 1, or 2 - index of the factually
      correct option.

- "title": a clear, professional YouTube Shorts title for the WHOLE video,
  max 90 characters. At most 1 emoji, or none.
- "description": 1-2 concise, professional sentences (no hype, no filler),
  followed on a new line by EXACTLY 3 hashtags for wider reach: #shorts,
  #ai, and one topic-specific hashtag (each lowercase, space separated).
- "tags": array of 6-10 relevant lowercase tags (no # symbol), must include
  "shorts" and "ai".

The 3 questions must feel like a connected, well-researched mini-series on
the same broad topic — each fact accurate, specific, and self-contained.
Keep content factual, safe, and non-controversial.
"""


def build_user_prompt(topic, format_type):
    return (
        f"Topic: {topic}\n"
        f"Style: {format_type}\n"
        f"Language: English only.\n\n"
        f"Generate the JSON now, with exactly 3 REAL, verifiable facts and "
        f"exactly 3 hashtags (#shorts #ai + one topic hashtag). Be precise, "
        f"professional, and concise — no filler, no placeholder answers."
    )


_GENERIC_OPTION_MARKERS = ("option a", "option b", "option c", "not sure",
                            "true", "false", "yes", "no", "maybe")


def validate_script(data):
    """
    يتحقق من صحة بنية المخرج + يرفض الأجوبة الوهمية (Option A/B/C ...).
    يرجّع True لو صحيح، False لو خاصو يترفض.
    """
    if "questions" not in data or len(data["questions"]) != 3:
        return False

    for q in data["questions"]:
        for key in ("lines", "narration", "quiz_question", "quiz_options", "quiz_answer_index"):
            if key not in q:
                return False
        options = q["quiz_options"]
        if len(options) != 3:
            return False
        generic_count = sum(
            1 for opt in options if str(opt).strip().lower() in _GENERIC_OPTION_MARKERS
        )
        if generic_count >= 2:
            # أغلب الأجوبة وهمية/عامة — نرفض هاد السكريبت
            return False

    for key in ("title", "description", "tags"):
        if key not in data:
            return False

    return True

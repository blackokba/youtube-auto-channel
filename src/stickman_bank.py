"""
stickman_bank.py - قصص ستيك مان جاهزة (حقائق معروفة وموثوقة) تُستعمل كـ fallback أخير
لو فشل Groq و Gemini و OpenAI جميعًا، أو في وضع --demo (بلا إنترنت).
لإضافة قصة جديدة: انسخ شكل أي قصة أدناه (نفس مفاتيح المحرك).
"""
import copy
import random

from src.logger import Logger
from src.stickman_script import normalize_script

_RAW_STORIES = [
    {
        "title": "Why can't you tickle yourself?",
        "description": "Your brain predicts your own touch and turns the signal down. "
                       "Here is why someone else's tickle works but yours doesn't.\n#shorts #psychology #brain",
        "tags": ["shorts", "psychology", "brain", "science", "tickle", "facts"],
        "theme": "light",
        "keywords": ["tickle", "brain", "touch", "laugh"],
        "scenes": [
            {"theme": "room", "props": ["lamp", "chair"], "narration": "Ever notice that you can't tickle yourself?",
             "chars": [{"pose": "shrug"}], "title": "WHY CAN'T YOU|TICKLE YOURSELF?",
             "icons": ["question", "question"]},
            {"theme": "room", "props": ["lamp"], "narration": "When someone else tickles you, you burst out laughing.",
             "chars": [{"pose": "laugh"}, {"pose": "tickle"}], "bubble": "HA HA HA!"},
            {"theme": "room", "props": ["chair"], "narration": "But when you do it yourself, nothing happens.",
             "chars": [{"pose": "tickle_self"}], "title": "NOTHING."},
            {"theme": "classroom", "board": "BRAIN PREDICTS|YOUR OWN TOUCH", "narration": "Your brain predicts the feeling of your own touch, because you are the one causing it.",
             "chars": [{"pose": "think"}], "bubble": "I'M MOVING MY OWN HAND", "bubble_kind": "think"},
            {"theme": "classroom", "board": "PREDICTED|= TURNED DOWN", "narration": "Since the touch is predicted, your brain turns the signal down, so it feels dull instead of ticklish.",
             "chars": [{"pose": "talk", "accessory": "glasses"}], "bubble": "PREDICTED = IGNORED",
             "icons": ["bulb", "cross"]},
            {"theme": "room", "props": ["lamp", "tv"], "narration": "Surprise is the secret. Your brain can't cancel a touch it never saw coming.",
             "chars": [{"pose": "celebrate"}], "icons": ["star"]},
        ],
    },
    {
        "title": "Why do we get goosebumps?",
        "description": "Goosebumps are a leftover reflex from our hairy ancestors.\n#shorts #biology #facts",
        "tags": ["shorts", "biology", "body", "goosebumps", "science", "facts"],
        "theme": "sky",
        "keywords": ["goosebump", "cold", "skin", "hair", "body"],
        "scenes": [
            {"theme": "evening", "props": ["tree"], "narration": "Why do you get goosebumps when you're cold, or hear an amazing song?",
             "chars": [{"pose": "cold"}], "title": "WHY DO WE GET|GOOSEBUMPS?", "icons": ["snow", "music"]},
            {"theme": "classroom", "board": "TINY MUSCLES|PULL HAIRS UP", "narration": "Tiny muscles at the base of each hair pull it upright, and that pulls the skin into little bumps.",
             "chars": [{"pose": "point"}], "bubble": "TINY MUSCLES!"},
            {"theme": "outdoor", "props": ["tree"], "narration": "Our furry ancestors used this to trap warm air in their fur, and to look bigger to enemies.",
             "chars": [{"pose": "angry", "accessory": "cap"}, {"pose": "shock"}], "bubble": "LOOK BIGGER!"},
            {"theme": "room", "props": ["lamp"], "narration": "Humans have far less hair, so today it does almost nothing to keep us warm.",
             "chars": [{"pose": "shrug"}], "icons": ["question"]},
            {"theme": "room", "props": ["tv"], "narration": "It still triggers with strong emotions too, like fear, or music that really moves you.",
             "chars": [{"pose": "celebrate"}], "icons": ["music", "heart"]},
            {"theme": "outdoor", "narration": "So goosebumps are a leftover reflex from our hairy past.",
             "chars": [{"pose": "think"}], "bubble": "LEFTOVER REFLEX", "bubble_kind": "think"},
        ],
    },
    {
        "title": "Which animal has three hearts and blue blood?",
        "description": "The octopus has three hearts and copper-based blue blood.\n#shorts #animals #ocean",
        "tags": ["shorts", "animals", "octopus", "ocean", "science", "facts"],
        "theme": "sky",
        "keywords": ["octopus", "heart", "blood", "ocean", "animal"],
        "scenes": [
            {"theme": "ocean", "narration": "Which animal has three hearts and blue blood?",
             "chars": [{"pose": "shock"}], "title": "THREE HEARTS,|BLUE BLOOD", "icons": ["heart", "heart", "heart"]},
            {"theme": "ocean", "narration": "The octopus. Two of its hearts pump blood through the gills, and the third sends it to the rest of the body.",
             "chars": [{"pose": "point"}], "bubble": "2 + 1 = 3 HEARTS"},
            {"theme": "lab", "props": ["flask", "table"], "narration": "Its blood is blue because it carries oxygen with copper-based hemocyanin instead of iron-based hemoglobin.",
             "chars": [{"pose": "talk", "accessory": "glasses"}], "bubble": "COPPER, NOT IRON"},
            {"theme": "ocean", "narration": "Copper-based blood works well in cold, low-oxygen water, which is where many octopuses live.",
             "chars": [{"pose": "cold"}], "icons": ["snow"]},
            {"theme": "ocean", "narration": "And when an octopus swims, its main heart actually stops beating, which is one reason it prefers to crawl.",
             "chars": [{"pose": "walk"}], "icons": ["heart"]},
            {"theme": "ocean", "narration": "Three hearts, blue blood, and a very strange way to move.",
             "chars": [{"pose": "celebrate"}], "icons": ["star"]},
        ],
    },
    {
        "title": "Why do onions make you cry?",
        "description": "Cutting an onion releases a gas that irritates your eyes.\n#shorts #science #kitchen",
        "tags": ["shorts", "science", "onion", "chemistry", "cooking", "facts"],
        "theme": "mint",
        "keywords": ["onion", "cry", "tears", "eyes", "kitchen"],
        "scenes": [
            {"theme": "room", "props": ["table"], "narration": "Why do onions make you cry when you cut them?",
             "chars": [{"pose": "sad"}], "title": "WHY DO ONIONS|MAKE YOU CRY?", "icons": ["question"]},
            {"theme": "room", "props": ["table"], "narration": "Cutting an onion breaks its cells and mixes chemicals that were stored apart.",
             "chars": [{"pose": "point"}], "bubble": "CELLS BREAK"},
            {"theme": "lab", "props": ["flask"], "narration": "They react to form a gas that drifts up toward your eyes.",
             "chars": [{"pose": "talk"}], "bubble": "SNEAKY GAS", "icons": ["warning"]},
            {"theme": "room", "props": ["table"], "narration": "When the gas touches the moisture on your eyes, it makes a mild irritant, and your nerves sense it.",
             "chars": [{"pose": "shock"}], "icons": ["exclaim"]},
            {"theme": "room", "props": ["table"], "narration": "Your eyes respond by making extra tears to wash the irritant away.",
             "chars": [{"pose": "sad"}], "bubble": "WASH IT OUT"},
            {"theme": "room", "props": ["table", "book"], "narration": "A sharp knife damages fewer cells, so you may cry a little less.",
             "chars": [{"pose": "celebrate"}], "icons": ["check"]},
        ],
    },
    {
        "title": "Why is the sky blue?",
        "description": "Sunlight scatters in the air, and blue light scatters the most.\n#shorts #physics #sky",
        "tags": ["shorts", "physics", "sky", "light", "science", "facts"],
        "theme": "sky",
        "keywords": ["sky", "blue", "light", "sunset", "atmosphere"],
        "scenes": [
            {"theme": "outdoor", "props": ["tree"], "narration": "Why is the sky blue, and not some other color?",
             "chars": [{"pose": "idle"}], "title": "WHY IS THE|SKY BLUE?", "icons": ["question"]},
            {"theme": "classroom", "board": "WHITE LIGHT|= ALL COLORS", "narration": "Sunlight looks white, but it is actually a mix of every color.",
             "chars": [{"pose": "talk"}], "bubble": "WHITE = ALL COLORS", "icons": ["star"]},
            {"theme": "outdoor", "narration": "As it passes through the air, tiny gas molecules scatter the light in every direction.",
             "chars": [{"pose": "point"}], "bubble": "SCATTERING"},
            {"theme": "classroom", "board": "BLUE SCATTERS|MORE THAN RED", "narration": "Blue light has a shorter wavelength, so it scatters much more than red light.",
             "chars": [{"pose": "talk", "accessory": "glasses"}], "bubble": "BLUE SCATTERS MORE"},
            {"theme": "outdoor", "props": ["tree"], "narration": "So blue light bounces all across the sky and reaches your eyes from every direction.",
             "chars": [{"pose": "shock"}], "icons": ["bulb"]},
            {"theme": "outdoor", "narration": "Violet scatters even more, but the sun gives off less of it, and our eyes are less sensitive to it.",
             "chars": [{"pose": "shrug"}], "icons": ["question"]},
            {"theme": "sunset", "narration": "At sunset, light travels through much more air, so the blue is scattered away and the reds remain.",
             "chars": [{"pose": "celebrate"}], "icons": ["star"]},
        ],
    },
]


def _build():
    stories = []
    for raw in _RAW_STORIES:
        norm = normalize_script(raw)
        if norm is None:
            raise ValueError(f"Invalid built-in story: {raw.get('title')}")
        norm["keywords"] = raw.get("keywords", [])
        stories.append(norm)
    return stories


STORIES = _build()


def pick_story(topic=None, avoid=()):
    """
    يختار قصة تناسب الموضوع بالكلمات المفتاحية، وإلا عشوائية، مع تجنّب العناوين في avoid.
    يرجّع نسخة مستقلة، أو None لو استُعملت كل القصص (لا نكرر فيديو على القناة).
    """
    pool_all = [s for s in STORIES if s["title"] not in set(avoid)]
    if not pool_all:
        return None
    topic_l = (topic or "").lower()
    scored = [(sum(1 for k in s["keywords"] if k in topic_l), s) for s in pool_all]
    best = max(score for score, _ in scored)
    pool = [s for score, s in scored if score == best]
    story = copy.deepcopy(random.choice(pool))
    Logger.info(f"Using built-in story: {story['title']}")
    return story

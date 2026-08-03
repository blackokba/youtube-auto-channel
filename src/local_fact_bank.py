"""
local_fact_bank.py - بنك حقائق حقيقية (verified) مستعمل كـ fallback أخير
لو Groq و Gemini و OpenAI طاحو جميعًا. كل حقيقة عندها جواب صحيح حقيقي
(بلا "Option A/B/C" وهمية).
"""
import random

FACT_BANK = [
    {
        "lines": ["$ anglo-zanzibar war", "> declared 09:02 am", "> surrendered 09:40 am"],
        "narration": "The Anglo-Zanzibar War of 1896 remains the shortest "
                     "recorded war in history, lasting only 38 minutes "
                     "before Zanzibar's forces surrendered.",
        "quiz_question": "How long did the Anglo-Zanzibar War last?",
        "quiz_options": ["38 minutes", "6 hours", "2 days"],
        "quiz_answer_index": 0,
    },
    {
        "lines": ["$ honey shelf life", "> low moisture, high acidity", "> 3000-year jars found edible"],
        "narration": "Archaeologists found pots of honey in ancient Egyptian "
                     "tombs that were still perfectly edible after more than "
                     "three thousand years.",
        "quiz_question": "Can properly sealed honey spoil over time?",
        "quiz_options": ["No, it never spoils", "Yes, within 5 years", "Yes, within 1 year"],
        "quiz_answer_index": 0,
    },
    {
        "lines": ["$ octopus anatomy", "> 2 branchial hearts", "> 1 systemic heart"],
        "narration": "An octopus has three hearts: two pump blood to the "
                     "gills, while the third pumps it to the rest of the body.",
        "quiz_question": "How many hearts does an octopus have?",
        "quiz_options": ["1", "2", "3"],
        "quiz_answer_index": 2,
    },
    {
        "lines": ["$ great wall of china", "> not visible from space", "> too narrow, similar color"],
        "narration": "Contrary to popular belief, the Great Wall of China is "
                     "not visible to the naked eye from space, according to "
                     "multiple astronauts.",
        "quiz_question": "Is the Great Wall of China visible from space?",
        "quiz_options": ["No, that's a myth", "Yes, easily", "Only at night"],
        "quiz_answer_index": 0,
    },
    {
        "lines": ["$ venus rotation", "> spins east to west", "> day longer than its year"],
        "narration": "Venus rotates so slowly that one full day on Venus "
                     "lasts longer than one full year, which takes only "
                     "225 Earth days.",
        "quiz_question": "Which is longer on Venus: a day or a year?",
        "quiz_options": ["A day", "A year", "They're equal"],
        "quiz_answer_index": 0,
    },
    {
        "lines": ["$ human bone count", "> 300 bones at birth", "> 206 bones as adult"],
        "narration": "Babies are born with about three hundred bones, but "
                     "many fuse together during growth, leaving adults with "
                     "two hundred and six.",
        "quiz_question": "How many bones does an adult human have?",
        "quiz_options": ["150", "206", "300"],
        "quiz_answer_index": 1,
    },
    {
        "lines": ["$ eiffel tower height", "> grows in summer heat", "> up to 15 cm taller"],
        "narration": "The Eiffel Tower can grow up to fifteen centimeters "
                     "taller in summer, as heat causes the iron structure "
                     "to expand.",
        "quiz_question": "Why does the Eiffel Tower get taller in summer?",
        "quiz_options": ["Thermal expansion of iron", "New panels added", "Optical illusion"],
        "quiz_answer_index": 0,
    },
    {
        "lines": ["$ sahara desert", "> once a green savanna", "> shifted ~6000 years ago"],
        "narration": "The Sahara Desert was a green, fertile savanna until "
                     "about six thousand years ago, when a shift in Earth's "
                     "orbit dried it out.",
        "quiz_question": "What was the Sahara like about 10,000 years ago?",
        "quiz_options": ["A green savanna", "Frozen tundra", "Already a desert"],
        "quiz_answer_index": 0,
    },
    {
        "lines": ["$ bananas are berries", "> strawberries are not", "> botanical classification"],
        "narration": "Botanically speaking, bananas are classified as "
                     "berries, while strawberries actually are not berries "
                     "at all.",
        "quiz_question": "Which fruit is botanically classified as a berry?",
        "quiz_options": ["Strawberry", "Banana", "Neither"],
        "quiz_answer_index": 1,
    },
    {
        "lines": ["$ mount everest growth", "> tectonic plates collide", "> grows ~4mm per year"],
        "narration": "Mount Everest is still growing today, gaining about "
                     "four millimeters in height each year due to ongoing "
                     "tectonic plate collisions.",
        "quiz_question": "Is Mount Everest still growing today?",
        "quiz_options": ["Yes, about 4mm a year", "No, it's stable", "It's shrinking"],
        "quiz_answer_index": 0,
    },
    {
        "lines": ["$ wifi speed vs light", "> wifi = radio waves", "> travels at light speed"],
        "narration": "Wi-Fi signals are a form of radio wave, which means "
                     "they travel through the air at the speed of light.",
        "quiz_question": "What type of wave does Wi-Fi use?",
        "quiz_options": ["Sound wave", "Radio wave", "Infrared wave"],
        "quiz_answer_index": 1,
    },
    {
        "lines": ["$ oxford vs aztec empire", "> oxford teaching began 1096", "> aztec empire founded 1428"],
        "narration": "The University of Oxford had already been teaching "
                     "for over three hundred years before the Aztec Empire "
                     "was even founded.",
        "quiz_question": "Which is older: Oxford University or the Aztec Empire?",
        "quiz_options": ["Oxford University", "The Aztec Empire", "Founded the same year"],
        "quiz_answer_index": 0,
    },
]


def pick_three_facts(exclude_questions=None):
    """يختار 3 حقائق عشوائية من البنك، بتجنب التكرار قدر الإمكان."""
    exclude_questions = exclude_questions or []
    available = [f for f in FACT_BANK if f["quiz_question"] not in exclude_questions]
    if len(available) < 3:
        available = FACT_BANK
    return random.sample(available, 3)

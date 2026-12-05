"""Practice question bank (local, no API). Each category suggests an established answer structure."""
from __future__ import annotations

import random
from dataclasses import dataclass

QUESTIONS_VERSION = 'questions-1.0'


@dataclass(frozen=True)
class Category:
    name: str
    framework: str
    steps: tuple[str, ...]
    seconds: str
    questions: tuple[str, ...]


CATEGORIES = (
    Category('Interview', 'STAR', ('Situation', 'Task', 'Action', 'Result'), '60–90 s', (
        'Tell me about a time you had to deliver bad news.',
        'Describe a time you disagreed with a teammate. How did you resolve it?',
        'Tell me about a project that did not go to plan.',
        'Describe a moment you had to learn something quickly.',
        'Tell me about a time you led without formal authority.',
        'Describe a decision you made with incomplete information.',
        'Tell me about a time you received tough feedback.',
        'Describe a time you persuaded someone to change their mind.',
        'Tell me about your proudest piece of work.',
        'Describe a time you had to juggle competing deadlines.',
    )),
    Category('Opinion', 'PREP', ('Point', 'Reason', 'Example', 'Point again'), '45–60 s', (
        'Should every student learn public speaking?',
        'Is remote work better than working in an office?',
        'Should phones be banned in classrooms?',
        'Is it better to be a specialist or a generalist?',
        'Should voting be compulsory?',
        'Does social media do more good than harm?',
        'Is failure necessary for success?',
        'Should cities be designed for cars or for people?',
        'Is it ever right to break a rule?',
        'Should a four-day work week be the norm?',
    )),
    Category('Story', 'Hook → Conflict → Turn → Lesson', ('Hook', 'Conflict', 'Turning point', 'Lesson'), '60–120 s', (
        'Tell the story of a mentor who changed how you think.',
        'Describe a place that feels like home and why.',
        'Tell the story of the hardest goodbye you have said.',
        'Describe a time a stranger surprised you.',
        'Tell the story of a mistake you are now grateful for.',
        'Describe the moment you first felt grown up.',
        'Tell the story behind something you own and treasure.',
        'Describe a risk you took and what it taught you.',
    )),
    Category('Explain it', 'What → Why → How', ('What it is', 'Why it matters', 'How it works'), '45–75 s', (
        'Explain how the internet gets a web page to your screen.',
        'Explain why the sky is blue to a ten-year-old.',
        'Explain a hobby of yours to someone who has never tried it.',
        'Explain what makes a great leader.',
        'Explain how a vaccine trains the immune system.',
        'Explain why sleep matters for learning.',
        'Explain the best advice you have ever been given.',
        'Explain how you would plan a perfect day in your city.',
    )),
    Category('Toast', 'Thank → Story → Wish', ('Thank the room', 'Share one story', 'Raise a wish'), '45–60 s', (
        'Give a toast at a best friend\'s wedding.',
        'Welcome new members to your team.',
        'Say a few words at a colleague\'s farewell.',
        'Open a graduation ceremony.',
        'Thank the volunteers at a community event.',
        'Celebrate a team that just shipped a big project.',
    )),
)

BY_NAME = {c.name: c for c in CATEGORIES}


@dataclass(frozen=True)
class Question:
    category: Category
    text: str


def pick(category: str | None = None, exclude: str | None = None, rng: random.Random | None = None) -> Question:
    """Random question, from one category (or any), never repeating `exclude` back to back."""
    rng = rng or random.Random()
    pool = [(c, q) for c in ([BY_NAME[category]] if category else CATEGORIES) for q in c.questions]
    choices = [x for x in pool if x[1] != exclude] or pool
    c, q = rng.choice(choices)
    return Question(c, q)

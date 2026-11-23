"""FAQ matching and ticket limits for the single-process development server."""
import re
from collections import deque
from threading import Lock
from time import monotonic

from flask import current_app

from models import Faq


def normalize(text):
    return " ".join(re.findall(r"\w+", text.casefold()))


def find_answer(message):
    text = normalize(message)
    if re.search(r"\b(employee|staff|human|agent|real person|(?:talk|speak) to someone)\b", text):
        return None

    best_score = 0
    answer = None
    for faq in Faq.query.all():
        if text == normalize(faq.question):
            return faq.answer
        score = sum(
            f" {normalize(keyword)} " in f" {text} "
            for keyword in faq.keywords.split(",") if keyword.strip()
        )
        if score > best_score:
            best_score, answer = score, faq.answer
        elif score == best_score:
            answer = None
    return answer


def reserve_ticket_slot(key):
    # Keep only successful reservations from the current minute.
    lock, recent = current_app.extensions["chat_ticket_limit"]
    with lock:
        now = monotonic()
        while recent and recent[0][0] <= now - 60:
            recent.popleft()
        if sum(owner == key for _, owner in recent) >= 5:
            return False
        recent.append((now, key))
        return True


def init_ticket_limit(state):
    state.app.extensions["chat_ticket_limit"] = Lock(), deque()

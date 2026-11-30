"""UC-10 All accounts, UC-11 Search, UC-12 Explore."""

import math

import repository
from services import AppError

PAGE_SIZE = 20
SEARCH_LIMIT = 50
POPULAR_LIMIT = 10


def total_pages():
    """UC-10: number of pages in the all-accounts list (at least 1)."""
    return max(1, math.ceil(repository.count_users() / PAGE_SIZE))


def list_users(page):
    """UC-10: one page (1-based) of every user, including me and people I follow."""
    page = max(1, page)
    return repository.get_all_users((page - 1) * PAGE_SIZE, PAGE_SIZE)


def search_users(text):
    """UC-11: partial, case-insensitive match on name or username."""
    text = (text or "").strip().lstrip("@")
    if not text:
        raise AppError("Please enter some text to search for.")
    return repository.search_users(text, SEARCH_LIMIT)


def popular_users():
    """UC-12: most-followed users first, with their follower counts."""
    return repository.get_popular_users(POPULAR_LIMIT)

"""UC-1 Sign up and UC-2 Log in."""

import re

import bcrypt
from neo4j.exceptions import ConstraintError

import repository
from services import AppError, clean_username

USERNAME_PATTERN = re.compile(r"^[a-z0-9_.]{3,30}$")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 6
MAX_PASSWORD_BYTES = 72  # bcrypt only accepts up to 72 bytes
INVALID_LOGIN = "Invalid username or password"


def hash_password(password):
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def validate_email(email):
    """Raise AppError unless email looks like name@domain.tld."""
    if not EMAIL_PATTERN.match(email):
        raise AppError("Please enter a valid email address (e.g. name@example.com).")


def register(name, username, email, password, bio=""):
    """UC-1: validate the sign-up form and create the user. Returns the username."""
    name = (name or "").strip()
    username = clean_username(username)
    email = (email or "").strip()
    bio = (bio or "").strip()
    password = password or ""

    if not name or not username or not email or not password:
        raise AppError("Name, username, email and password are all required.")
    if not USERNAME_PATTERN.match(username):
        raise AppError("Username must be 3-30 characters: letters, numbers, '_' or '.'.")
    validate_email(email)
    if len(password) < MIN_PASSWORD_LENGTH:
        raise AppError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")
    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise AppError("Password is too long (max 72 bytes).")

    taken_message = f"Username @{username} is already taken. Please choose another."
    if repository.username_exists(username):
        raise AppError(taken_message)
    try:
        return repository.create_user(username, name, email, hash_password(password), bio)
    except ConstraintError:
        # The uniqueness constraint is the safety net if two sign-ups race.
        raise AppError(taken_message)


def login(username, password):
    """UC-2: return the username on success; raise AppError otherwise."""
    username = clean_username(username)
    if not username or not password:
        raise AppError(INVALID_LOGIN)
    stored_hash = repository.get_password_hash(username)
    if not stored_hash:
        raise AppError(INVALID_LOGIN)
    try:
        ok = bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8"))
    except ValueError:  # e.g. password longer than bcrypt allows
        ok = False
    if not ok:
        raise AppError(INVALID_LOGIN)
    return username

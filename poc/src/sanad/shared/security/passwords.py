"""Password hashing with scrypt, from the standard library."""
import hashlib
import hmac
import os


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    return f"{salt.hex()}${hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1).hex()}"


def password_matches(password: str, stored: str) -> bool:
    return hmac.compare_digest(hash_password(password, bytes.fromhex(stored.partition("$")[0])), stored)


NOBODY = hash_password("no such person")


def password_matches_account(password: str, stored: str | None) -> bool:
    """Takes as long for an unknown name as for a wrong password, so names can't be guessed."""
    return password_matches(password, stored or NOBODY) and stored is not None

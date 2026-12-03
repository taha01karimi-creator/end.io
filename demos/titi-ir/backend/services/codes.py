"""Order tracking codes."""

import secrets

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
PREFIX = "CH-"


def generate(exists, length=6, attempts=50):
    for _ in range(attempts):
        code = PREFIX + "".join(secrets.choice(ALPHABET) for _ in range(length))
        if not exists(code):
            return code

    raise RuntimeError("could not generate a unique order code")

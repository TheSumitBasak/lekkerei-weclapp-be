import secrets
import string

def generate_password(length: int = 5) -> str:
    """Generate a cryptographically secure random password."""
    chars = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(chars) for _ in range(length))
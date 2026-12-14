from datetime import datetime, timedelta, timezone
from uuid import UUID
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError, VerificationError
from app.core.config import get_settings
from app.core.errors import Unauthorized

hasher = PasswordHasher()


def hash_password(password):
    return hasher.hash(password)


def verify_password(password, hashed):
    try:
        return hasher.verify(hashed, password)
    except (VerifyMismatchError, InvalidHashError, VerificationError):
        return False


def create_token(user_id):
    now = datetime.now(timezone.utc)
    payload = {'sub': str(user_id), 'iat': now, 'exp': now + timedelta(minutes=30)}
    return jwt.encode(payload, get_settings().jwt_secret.get_secret_value(), algorithm='HS256')


def token_user_id(token):
    try:
        data = jwt.decode(token, get_settings().jwt_secret.get_secret_value(), algorithms=['HS256'],
                          options={'require': ['sub', 'iat', 'exp']})
        return UUID(data['sub'])
    except (jwt.InvalidTokenError, ValueError, TypeError, KeyError):
        raise Unauthorized('Invalid or expired token') from None

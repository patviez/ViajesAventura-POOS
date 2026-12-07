import time
import bcrypt
from domain.user import User
from persistence.user_dao import UserDAO

MAX_PASSWORD_BYTES = 72  # limite de bcrypt
MAX_FAILED_ATTEMPTS = 5
LOCK_SECONDS = 60

_failed_attempts = {}  # email normalizado -> (intentos fallidos, instante de desbloqueo)
_dummy_hash = None


def _get_dummy_hash():
    global _dummy_hash
    if _dummy_hash is None:
        _dummy_hash = bcrypt.hashpw(b"contrasena-inexistente", bcrypt.gensalt())
    return _dummy_hash


def reset_login_attempts():
    _failed_attempts.clear()


def _register_failure(email):
    count, _ = _failed_attempts.get(email, (0, 0))
    count += 1
    locked_until = time.monotonic() + LOCK_SECONDS if count >= MAX_FAILED_ATTEMPTS else 0
    _failed_attempts[email] = (count, locked_until)


def hash_password(password):
    password = User.validate_password(password)
    data = password.encode("utf-8")
    if len(data) > MAX_PASSWORD_BYTES:
        raise ValueError("La contraseña admite como máximo 72 bytes.")
    return bcrypt.hashpw(data, bcrypt.gensalt()).decode("utf-8")


def authenticate(email, password):
    """Devuelve la sesión o None. Tras varios fallos seguidos bloquea el correo por un minuto."""
    try:
        email = User.normalize_email(email)
    except (TypeError, ValueError):
        return None
    if not isinstance(password, str):
        return None
    data = password.encode("utf-8")
    if not 0 < len(data) <= MAX_PASSWORD_BYTES:
        return None

    count, locked_until = _failed_attempts.get(email, (0, 0))
    if locked_until > time.monotonic():
        raise PermissionError("Demasiados intentos fallidos. Intente nuevamente en un minuto.")
    if locked_until:  # el bloqueo ya venció
        _failed_attempts.pop(email, None)

    user = UserDAO.find_by_email(email)
    # Se compara siempre contra un hash, exista o no el usuario, para no revelar cuentas por tiempo.
    stored = user.password_hash.encode("utf-8") if user is not None else _get_dummy_hash()
    if not bcrypt.checkpw(data, stored) or user is None:
        _register_failure(email)
        return None

    _failed_attempts.pop(email, None)
    return {"id": user.id, "full_name": user.full_name, "role": user.role}


def _create_user(full_name, email, password, role):
    user = User(full_name, email, hash_password(password), role)
    if UserDAO.find_by_email(user.email) is not None:
        raise ValueError("No se pudo crear la cuenta con esos datos.")
    return UserDAO.insert(user).id


def register_client(full_name, email, password):
    """Registro público (RF-09): el rol siempre es 'client'."""
    return _create_user(full_name, email, password, "client")


def create_admin(full_name, email, password):
    """Solo para la semilla inicial. No exponer en ningún menú."""
    return _create_user(full_name, email, password, "admin")

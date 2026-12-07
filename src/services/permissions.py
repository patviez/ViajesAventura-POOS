def require_session(session):
    if not isinstance(session, dict) or session.get("role") not in ("admin", "client"):
        raise PermissionError("Inicie sesion para continuar.")
    if type(session.get("id")) is not int:
        raise PermissionError("Sesion invalida.")


def require_admin(session):
    require_session(session)
    if session["role"] != "admin":
        raise PermissionError("Accion permitida solo para el administrador.")


def require_client(session):
    require_session(session)
    if session["role"] != "client":
        raise PermissionError("Accion permitida solo para clientes.")

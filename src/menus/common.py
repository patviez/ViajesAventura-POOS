from persistence.base_dao import DatabaseError

USER_ERRORS = (ValueError, TypeError, PermissionError, DatabaseError)


def run_safely(action, session):

    try:
        action(session)
    except USER_ERRORS as error:
        print(f"\n{error}")
    except (KeyboardInterrupt, EOFError):
        print("\nOperacion cancelada.")

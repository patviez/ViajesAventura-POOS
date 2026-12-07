def ask(message, validator, reader=input):
    while True:
        try:
            return validator(reader(message))
        except (TypeError, ValueError) as error:
            print(f"{error} Intente nuevamente.")


def positive_int(value):
    """Convierte la entrada en un entero positivo, con mensaje en español."""
    try:
        number = int(str(value).strip())
    except ValueError:
        raise ValueError("Debe ingresar un número entero.")
    if number < 1:
        raise ValueError("El número debe ser mayor o igual a 1.")
    return number


def confirm(message, reader=input):
    """Pide confirmación explícita (s/n) antes de una acción destructiva."""
    return reader(f"{message} (s/n): ").strip().lower() in ("s", "si", "sí")


def parse_date(value):
    """Valida una fecha AAAA-MM-DD."""
    from datetime import date
    try:
        return date.fromisoformat(str(value).strip()).isoformat()
    except ValueError:
        raise ValueError("La fecha debe tener el formato AAAA-MM-DD.")


def parse_id_list(value):
    """Convierte '1, 3, 2' en [1, 3, 2] (el orden indica el orden de visita)."""
    parts = [p for p in str(value).replace(" ", "").split(",") if p]
    if not parts:
        raise ValueError("Debe indicar al menos un ID.")
    return [positive_int(p) for p in parts]

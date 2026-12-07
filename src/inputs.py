def ask(message, validator, reader=input):
    while True:
        try:
            return validator(reader(message))
        except (TypeError, ValueError) as error:
            print(f"{error} Intente nuevamente.")


def positive_int(value):

    try:
        number = int(str(value).strip())
    except ValueError:
        raise ValueError("Debe ingresar un numero entero.")
    if number < 1:
        raise ValueError("El numero debe ser mayor o igual a 1.")
    return number


def confirm(message, reader=input):

    return reader(f"{message} (s/n): ").strip().lower() in ("s", "si", "si")


def parse_date(value):

    from datetime import date
    try:
        return date.fromisoformat(str(value).strip()).isoformat()
    except ValueError:
        raise ValueError("La fecha debe tener el formato AAAA-MM-DD.")


def parse_id_list(value):

    parts = [p for p in str(value).replace(" ", "").split(",") if p]
    if not parts:
        raise ValueError("Debe indicar al menos un ID.")
    return [positive_int(p) for p in parts]

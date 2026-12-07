import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from persistence.base_dao import DatabaseError  # noqa: E402
from persistence.create_db import create_tables  # noqa: E402
from persistence.destination_dao import DestinationDAO  # noqa: E402
from persistence.connection import get_engine  # noqa: E402
from seed import seed_initial_data  # noqa: E402
from services import destination_service as service  # noqa: E402
from services.auth import authenticate  # noqa: E402

DEMO = [
    ("Santiago", "Capital de Chile con cerros y museos", "City tour, Cerro San Cristóbal", 120000),
    ("Buenos Aires", "Capital cultural de Argentina", "Tango, barrio de Recoleta", 150000),
    ("Mendoza", "Región vitivinícola al pie de los Andes", "Cata de vinos, rafting", 180000),
]


def step(title):
    print(f"\n=== {title} ===")


def expect_error(label, action):
    try:
        action()
    except (ValueError, TypeError, PermissionError, DatabaseError) as error:
        print(f"[OK] {label}: {error}")
    else:
        print(f"[FALLO] {label}: debió rechazarse")


def login():
    from dotenv import load_dotenv
    load_dotenv()
    session = authenticate(os.getenv("ADMIN_EMAIL", ""), os.getenv("ADMIN_PASSWORD", ""))
    if session is None:
        raise SystemExit("No se pudo iniciar sesión como administrador. Revise ADMIN_EMAIL y "
                         "ADMIN_PASSWORD en el .env.")
    return session


def show(session):
    destinations = service.list_destinations(session)
    if not destinations:
        print("(sin destinos)")
    for destination in destinations:
        print(destination)


def main():
    create_tables()
    seed_initial_data()
    session = login()
    print(f"Motor de base de datos: {get_engine()}")

    if "--list" in sys.argv:
        step("Destinos guardados")
        show(session)
        return

    for name, *_ in DEMO:  # deja el escenario limpio si ya se ejecutó antes
        old = DestinationDAO.find_by_name(name)
        if old is not None and not DestinationDAO.is_in_package(old.id):
            DestinationDAO.delete(old.id)

    step("1. Crear (RF-01): Santiago, Buenos Aires y Mendoza")
    created = [service.create_destination(session, *data) for data in DEMO]
    for destination in created:
        print(f"Registrado: {destination}")

    step("2. Listar (RF-04)")
    show(session)

    step("3. Modificar (RF-02): sube el costo de Mendoza")
    mendoza = created[2]
    updated = service.update_destination(session, mendoza.id, mendoza.name, mendoza.description,
                                         mendoza.activities, 195000)
    print(f"Modificado: {updated}")

    step("4. Validaciones y errores")
    expect_error("nombre vacío", lambda: service.create_destination(session, "  ", "d", "a", 10))
    expect_error("costo negativo", lambda: service.create_destination(session, "X", "d", "a", -5))
    expect_error("costo no numérico", lambda: service.create_destination(session, "X", "d", "a", "abc"))
    expect_error("nombre duplicado", lambda: service.create_destination(session, "santiago", "d", "a", 10))
    expect_error("ID inexistente", lambda: service.update_destination(session, 9999, "X", "d", "a", 1))
    client = {"id": 0, "role": "client", "full_name": "Cliente"}
    expect_error("cliente sin permiso", lambda: service.list_destinations(client))

    step("5. Retirar (RF-03): Buenos Aires deja de ofrecerse")
    service.retire_destination(session, created[1].id)
    expect_error("retirar dos veces", lambda: service.retire_destination(session, created[1].id))

    step("6. Eliminar (RF-03): Santiago, que nunca fue usado")
    service.delete_destination(session, created[0].id)
    show(session)

    step("Listo")
    print("Cierre el programa y ejecute 'python src/demo_crud.py --list' para comprobar "
          "que los datos persisten.")


if __name__ == "__main__":
    main()

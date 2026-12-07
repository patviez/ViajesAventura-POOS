from domain.destination import Destination
from inputs import ask, confirm, positive_int
from persistence.base_dao import DatabaseError
from services import destination_service as service


def manage_destinations(session):
    actions = {"1": _register, "2": _list, "3": _modify, "4": _delete, "5": _retire}
    while True:
        print("\n--- Gestión de destinos ---")
        print("1. Registrar destino")
        print("2. Listar destinos")
        print("3. Modificar destino")
        print("4. Eliminar destino (solo si nunca fue usado)")
        print("5. Retirar destino (deja de ofrecerse)")
        print("0. Volver")
        option = input("Opción: ").strip()

        if option == "0":
            return
        if option not in actions:
            print("Opción no válida.")
            continue
        try:
            actions[option](session)
        except (ValueError, TypeError, PermissionError, DatabaseError) as error:
            print(f"\n{error}")


def _register(session):
    name = ask("Nombre: ", lambda v: Destination.validate_text(v, "El nombre", 80))
    description = ask("Descripción: ", lambda v: Destination.validate_text(v, "La descripción", 500))
    activities = ask("Actividades: ", lambda v: Destination.validate_text(v, "Las actividades", 500))
    cost = ask("Costo base: ", Destination.validate_cost)
    created = service.create_destination(session, name, description, activities, cost)
    print(f"Destino registrado con ID {created.id}.")


def _list(session):
    destinations = service.list_destinations(session)
    if not destinations:
        print("No hay destinos registrados.")
    for destination in destinations:
        print(destination)


def _modify(session):
    destination_id = ask("ID del destino: ", positive_int)
    current = service.get_destination(session, destination_id)
    print("(Deje vacío para mantener el valor actual)")
    name = input(f"Nombre [{current.name}]: ").strip() or current.name
    description = input(f"Descripción [{current.description}]: ").strip() or current.description
    activities = input(f"Actividades [{current.activities}]: ").strip() or current.activities
    cost = input(f"Costo base [{current.base_cost:g}]: ").strip() or current.base_cost
    service.update_destination(session, destination_id, name, description, activities, cost)
    print("Destino modificado.")


def _delete(session):
    destination_id = ask("ID del destino a eliminar: ", positive_int)
    current = service.get_destination(session, destination_id)
    if not confirm(f"¿Eliminar definitivamente '{current.name}'?"):
        print("Operación cancelada.")
        return
    service.delete_destination(session, destination_id)
    print("Destino eliminado.")


def _retire(session):
    destination_id = ask("ID del destino a retirar: ", positive_int)
    current = service.get_destination(session, destination_id)
    if not confirm(f"¿Retirar '{current.name}'? Dejará de ofrecerse en nuevos paquetes"):
        print("Operación cancelada.")
        return
    service.retire_destination(session, destination_id)
    print("Destino retirado. Los paquetes y viajes anteriores conservan su información.")

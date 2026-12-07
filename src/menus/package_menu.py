from inputs import ask, confirm, parse_date, parse_id_list, positive_int
from domain.package import Package
from domain.package_departure import PackageDeparture
from domain.read_models import money
from menus.common import run_safely
from services import destination_service, package_service


def manage_packages(session):
    actions = {"1": _create, "2": _list, "3": _modify, "4": _delete, "5": _schedule}
    while True:
        print("\n--- Gestión de paquetes ---")
        print("1. Crear paquete")
        print("2. Listar paquetes (itinerario, costo y salidas)")
        print("3. Modificar paquete (solo sin reservas)")
        print("4. Eliminar paquete (solo sin reservas)")
        print("5. Programar salida de un paquete")
        print("0. Volver")
        option = input("Opción: ").strip()
        if option == "0":
            return
        if option in actions:
            run_safely(actions[option], session)
        else:
            print("Opción no válida.")


def _show_active_destinations(session):
    active = [d for d in destination_service.list_destinations(session) if d.active]
    print("\nDestinos disponibles:")
    for destination in active:
        print(f"  {destination}")
    if not active:
        print("  (no hay destinos activos: registre al menos dos)")


def _create(session):
    _show_active_destinations(session)
    name = ask("Nombre del paquete: ", Package.validate_name)
    ids = ask("IDs de los destinos en orden de visita, separados por coma (mínimo 2): ", parse_id_list)
    package = package_service.create_package(session, name, ids)
    print(f"Paquete {package.id} creado. Costo total: {money(package.calculate_total_cost())}.")


def _list(session):
    packages = package_service.list_packages(session)
    if not packages:
        print("No hay paquetes registrados.")
    for package in packages:
        route = " → ".join(d.name + ("" if d.active else " (retirado)") for d in package.destinations)
        print(f"\n[Paquete {package.id}] {package.name} | {route} | costo total {money(package.calculate_total_cost())}")
        for departure in package_service.list_departures(session, package.id):
            print(f"    Salida {departure.id}: {departure.start_date} a {departure.end_date} | "
                  f"cupos {departure.available_slots}/{departure.total_slots} | "
                  f"{money(departure.price_per_traveler)} por viajero")


def _modify(session):
    package_id = ask("ID del paquete: ", positive_int)
    current = package_service.get_package(session, package_id)
    print("(Deje vacío para mantener el valor actual)")
    name = input(f"Nombre [{current.name}]: ").strip() or current.name
    _show_active_destinations(session)
    raw = input("Nuevos IDs de destinos en orden (vacío = mantener itinerario): ").strip()
    ids = parse_id_list(raw) if raw else None
    package_service.update_package(session, package_id, name, ids)
    print("Paquete modificado.")


def _delete(session):
    package_id = ask("ID del paquete a eliminar: ", positive_int)
    current = package_service.get_package(session, package_id)
    if not confirm(f"¿Eliminar '{current.name}' y sus salidas?"):
        print("Operación cancelada.")
        return
    package_service.delete_package(session, package_id)
    print("Paquete eliminado.")


def _schedule(session):
    package_id = ask("ID del paquete: ", positive_int)
    package = package_service.get_package(session, package_id)
    cost = package.calculate_total_cost()
    start = ask("Fecha de inicio (AAAA-MM-DD): ", parse_date)
    end = ask("Fecha de fin (AAAA-MM-DD): ", parse_date)
    slots = ask("Cupos: ", lambda v: PackageDeparture.validate_slots(positive_int(v)))
    raw = input(f"Precio por viajero [{money(cost)} = costo total, Enter para aceptar]: ").strip()
    price = PackageDeparture.validate_price(raw) if raw else None
    departure = package_service.schedule_departure(session, package_id, start, end, slots, price)
    print(f"Salida {departure.id} programada con {departure.total_slots} cupos a "
          f"{money(departure.price_per_traveler)} por viajero.")


def check_availability(session):
    offers = package_service.list_offers(session)
    if not offers:
        print("\nNo hay salidas programadas.")
    for offer in offers:
        print(offer)

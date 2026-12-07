from domain.passenger import Passenger
from domain.read_models import STATUS_ES, money
from inputs import ask, confirm, parse_date, positive_int
from menus.common import run_safely
from services import package_service, progress_service, reservation_service


def make_reservation(session):
    """RF-11: el cliente elige una salida e identifica a cada pasajero."""
    offers = [o for o in package_service.list_offers(session) if o.is_available]
    if not offers:
        print("\nNo hay salidas con cupos disponibles.")
        return
    print("\nSalidas con cupos disponibles:")
    for offer in offers:
        print(offer)
    departure_id = ask("\nID de la salida que desea reservar: ", positive_int)
    chosen = next((o for o in offers if o.departure_id == departure_id), None)
    if chosen is None:
        print("Esa salida no está disponible.")
        return
    travelers = ask(f"Número de viajeros (máximo {chosen.available_slots}): ", positive_int)
    if travelers > chosen.available_slots:
        print(f"Solo quedan {chosen.available_slots} cupos en esa salida.")
        return

    passengers = []
    for number in range(1, travelers + 1):
        print(f"\nPasajero {number} de {travelers}")
        name = ask("  Nombre completo: ", Passenger.validate_full_name)
        document = ask("  Documento: ", Passenger.validate_document)
        passengers.append((name, document))

    total = chosen.price_per_traveler * travelers
    print(f"\nResumen: {chosen.package_name} | {chosen.start_date} a {chosen.end_date} | "
          f"{travelers} viajero(s) x {money(chosen.price_per_traveler)} = {money(total)}")
    if not confirm("¿Confirmar la reserva?"):
        print("Reserva cancelada; no se descontaron cupos.")
        return
    reservation = reservation_service.reserve(session, departure_id, passengers)
    print(f"Reserva {reservation.id} confirmada. Total: {money(reservation.total_paid)}.")


def show_history(session):
    """RF-12: el cliente ve solo sus reservas y puede abrir el detalle con el avance de su viaje."""
    rows = reservation_service.list_my_reservations(session)
    if not rows:
        print("\nAún no tiene reservas.")
        return
    print("\nSu historial de reservas:")
    for row in rows:
        print(row.describe())
    raw = input("\nIngrese el ID de una reserva para ver pasajeros y avance (Enter para volver): ").strip()
    if raw:
        _print_detail(reservation_service.get_reservation_detail(session, positive_int(raw)))


def cancel_reservation(session):
    """RF-15."""
    rows = [r for r in reservation_service.list_my_reservations(session) if r.status == "confirmed"]
    if not rows:
        print("\nNo tiene reservas confirmadas.")
        return
    for row in rows:
        print(row.describe())
    reservation_id = ask("\nID de la reserva a cancelar: ", positive_int)
    if not confirm("¿Cancelar la reserva? Los cupos volverán a la salida"):
        print("Operación cancelada.")
        return
    reservation_service.cancel_reservation(session, reservation_id)
    print("Reserva cancelada.")


def list_reservations(session):
    """Administrador: todas las reservas."""
    rows = reservation_service.list_all_reservations(session)
    if not rows:
        print("\nNo hay reservas registradas.")
    for row in rows:
        print(row.describe(show_client=True))


def _print_detail(detail):
    print(f"\n{detail.reservation.describe(show_client=True)}")
    for passenger in detail.passengers:
        print(f"\nPasajero {passenger.passenger_id}: {passenger.full_name} ({passenger.document_number}) "
              f"- Viaje: {STATUS_ES[passenger.trip_status]}")
        for stage in passenger.stages:
            print(stage)


def show_progress(session):
    """RF-14: administrador consulta el avance de una reserva."""
    reservation_id = ask("ID de la reserva: ", positive_int)
    _print_detail(reservation_service.get_reservation_detail(session, reservation_id))


def register_progress(session):
    """RF-13."""
    reservation_id = ask("ID de la reserva: ", positive_int)
    detail = reservation_service.get_reservation_detail(session, reservation_id)
    _print_detail(detail)
    passenger_id = ask("\nID del pasajero: ", positive_int)
    passenger = next((p for p in detail.passengers if p.passenger_id == passenger_id), None)
    if passenger is None:
        print("Ese pasajero no pertenece a la reserva.")
        return
    destination_id = ask("ID del destino (etapa): ", positive_int)
    option = ask("Estado: 1) En curso  2) Completada: ", lambda v: v if v in ("1", "2") else _bad())
    raw_date = input("Fecha (AAAA-MM-DD, Enter = hoy): ").strip()
    day = parse_date(raw_date) if raw_date else None
    progress_service.register_progress(session, reservation_id, passenger_id, destination_id,
                                       "in_progress" if option == "1" else "completed", day)
    print("Avance registrado.")


def _bad():
    raise ValueError("Elija 1 o 2.")


def passengers_report(session):
    """RF-16: pasajeros por paquete, período y estado."""
    packages = package_service.list_packages(session)
    for package in packages:
        print(f"  [Paquete {package.id}] {package.name}")
    raw = input("ID del paquete (Enter = todos): ").strip()
    package_id = positive_int(raw) if raw else None
    raw_from = input("Salidas desde (AAAA-MM-DD, Enter = sin límite): ").strip()
    raw_to = input("Salidas hasta (AAAA-MM-DD, Enter = sin límite): ").strip()
    raw_status = input("Estado: 1) Pendiente  2) Viajando  3) Finalizado  (Enter = todos): ").strip()
    status = {"": None, "1": "pending", "2": "traveling", "3": "finished"}.get(raw_status, "?")
    rows, counts = progress_service.passengers_report(session, package_id, raw_from or None,
                                                      raw_to or None, status)
    print(f"\nTotales -> pendientes: {counts['pending']} | viajando: {counts['traveling']} | "
          f"finalizados: {counts['finished']}")
    for row in rows:
        print(row)
    if not rows:
        print("Sin pasajeros para ese filtro.")

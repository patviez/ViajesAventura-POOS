from datetime import date
from domain.package import Package
from domain.package_departure import PackageDeparture
from persistence.departure_dao import DepartureDAO
from persistence.destination_dao import DestinationDAO
from persistence.package_dao import PackageDAO
from services.permissions import require_admin, require_session


def _build_package(name, destination_ids, package_id=None):
    package = Package(name, id=package_id)
    for destination_id in destination_ids:
        destination = DestinationDAO.find_by_id(destination_id)
        if destination is None:
            raise ValueError(f"El destino {destination_id} no existe.")
        package.add_destination(destination)  # rechaza destinos retirados o repetidos
    package.validate_itinerary()              # al menos 2 destinos
    return package


def _ensure_unique_name(name, current_id=None):
    existing = PackageDAO.find_by_name(name)
    if existing is not None and existing.id != current_id:
        raise ValueError("Ya existe un paquete con ese nombre.")


def _get_existing(package_id):
    package = PackageDAO.find_with_destinations(package_id)
    if package is None:
        raise ValueError("El paquete no existe.")
    return package


def create_package(session, name, destination_ids):
    """RF-05: paquete con al menos 2 destinos activos en orden de visita."""
    require_admin(session)
    package = _build_package(name, destination_ids)
    _ensure_unique_name(package.name)
    return PackageDAO.insert(package)


def list_packages(session):
    """RF-06: cada paquete incluye sus destinos y calcula su costo total."""
    require_admin(session)
    return PackageDAO.list_with_destinations()


def get_package(session, package_id):
    require_admin(session)
    return _get_existing(package_id)


def update_package(session, package_id, name, destination_ids=None):
    """RF-07: solo si no tiene reservas. Sin destination_ids se conserva el itinerario actual."""
    require_admin(session)
    current = _get_existing(package_id)
    if destination_ids is None:
        package = Package(name, id=package_id)
        package.destinations = current.destinations
    else:
        package = _build_package(name, destination_ids, package_id)
    _ensure_unique_name(package.name, current_id=package_id)
    return PackageDAO.update(package)


def delete_package(session, package_id):
    """RF-07: solo si no tiene reservas; elimina también sus salidas."""
    require_admin(session)
    _get_existing(package_id)
    return PackageDAO.delete_with_departures(package_id)


def schedule_departure(session, package_id, start_date, end_date, total_slots, price_per_traveler=None):
    """RF-17: salida con fechas, cupos y precio. Por defecto el precio es el costo total del paquete."""
    require_admin(session)
    package = _get_existing(package_id)
    package.validate_itinerary()
    price = package.calculate_total_cost() if price_per_traveler is None else price_per_traveler
    departure = PackageDeparture(package_id, start_date, end_date, total_slots, price)
    if departure.start_date < date.today().isoformat():
        raise ValueError("La fecha de inicio no puede estar en el pasado.")
    return DepartureDAO.insert(departure)


def list_departures(session, package_id):
    require_admin(session)
    _get_existing(package_id)
    return DepartureDAO.list_for_package(package_id)


def list_offers(session, package_id=None):
    """RF-08: oferta vigente para administrador y cliente; las salidas sin cupos figuran no disponibles."""
    require_session(session)
    return DepartureDAO.list_offers(date.today().isoformat(), package_id)

from domain.destination import Destination
from persistence.destination_dao import DestinationDAO
from services.permissions import require_admin


def _ensure_unique_name(name, current_id=None):
    existing = DestinationDAO.find_by_name(name)
    if existing is not None and existing.id != current_id:
        raise ValueError("Ya existe un destino con ese nombre.")


def _get_existing(destination_id):
    destination = DestinationDAO.find_by_id(destination_id)
    if destination is None:
        raise ValueError("El destino no existe.")
    return destination


def create_destination(session, name, description, activities, base_cost):
    """RF-01: registra un destino válido y con nombre único."""
    require_admin(session)
    destination = Destination(name, description, activities, base_cost)
    _ensure_unique_name(destination.name)
    return DestinationDAO.insert(destination)


def list_destinations(session):
    """RF-04: lista todos los destinos (los retirados se marcan como tales)."""
    require_admin(session)
    return DestinationDAO.list_all()


def get_destination(session, destination_id):
    require_admin(session)
    return _get_existing(destination_id)


def update_destination(session, destination_id, name, description, activities, base_cost):
    """RF-02: modifica los datos; el estado (activo/retirado) no cambia aquí."""
    require_admin(session)
    current = _get_existing(destination_id)
    destination = Destination(name, description, activities, base_cost,
                              id=destination_id, active=current.active)
    _ensure_unique_name(destination.name, current_id=destination_id)
    DestinationDAO.update(destination)
    return destination


def delete_destination(session, destination_id):
    """RF-03: elimina solo si nunca fue usado en un paquete."""
    require_admin(session)
    _get_existing(destination_id)
    if DestinationDAO.is_in_package(destination_id):
        raise ValueError("No se puede eliminar: el destino pertenece a un paquete. Puede retirarlo.")
    return DestinationDAO.delete(destination_id)


def retire_destination(session, destination_id):
    """RF-03: el destino deja de ofrecerse, pero los paquetes y viajes anteriores lo conservan."""
    require_admin(session)
    destination = _get_existing(destination_id)
    destination.retire()
    return DestinationDAO.set_active(destination_id, False)

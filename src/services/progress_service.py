from datetime import date
from persistence.package_dao import PackageDAO
from persistence.progress_dao import ProgressDAO
from persistence.reservation_dao import ReservationDAO
from services.permissions import require_admin

TRIP_STATUSES = ("pending", "traveling", "finished")


def _parse_date(value, label="La fecha"):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} debe tener el formato AAAA-MM-DD.")


def register_progress(session, reservation_id, passenger_id, destination_id, status, date_iso=None):
    """RF-13: el administrador registra una etapa de un pasajero, con fecha y responsable."""
    require_admin(session)
    row = ReservationDAO.find_row(reservation_id)
    if row is None:
        raise ValueError("La reserva no existe.")
    if row.status != "confirmed":
        raise ValueError("La reserva está cancelada y no admite avances.")
    if all(p.id != passenger_id for p in ReservationDAO.list_passengers(reservation_id)):
        raise ValueError("El pasajero no pertenece a la reserva.")
    progress = ProgressDAO.find(passenger_id, destination_id)
    if progress is None:
        raise ValueError("La etapa no corresponde al viaje del pasajero.")

    day = _parse_date(date_iso or date.today().isoformat())
    if day > date.today():
        raise ValueError("La fecha del avance no puede ser futura.")

    if status == "in_progress":
        progress.start(day.isoformat(), session["id"])
    elif status == "completed":
        progress.complete(day.isoformat(), session["id"])
    else:
        raise ValueError("Solo puede registrar una etapa en curso o completada.")
    ProgressDAO.update(progress)
    return progress


def passengers_report(session, package_id=None, date_from=None, date_to=None, status=None):
    """RF-16: pasajeros por paquete, período (inicio de la salida) y estado del viaje."""
    require_admin(session)
    if package_id is not None and PackageDAO.find_by_id(package_id) is None:
        raise ValueError("El paquete no existe.")
    start = _parse_date(date_from, "La fecha inicial").isoformat() if date_from else None
    end = _parse_date(date_to, "La fecha final").isoformat() if date_to else None
    if start and end and end < start:
        raise ValueError("La fecha final no puede ser anterior a la inicial.")
    if status is not None and status not in TRIP_STATUSES:
        raise ValueError("Estado no válido.")

    rows = ProgressDAO.passenger_report(package_id, start, end)
    counts = {s: sum(1 for r in rows if r.trip_status == s) for s in TRIP_STATUSES}
    if status is not None:
        rows = [r for r in rows if r.trip_status == status]
    return rows, counts

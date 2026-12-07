from datetime import date
from domain.passenger import Passenger
from domain.progress import PassengerProgress
from domain.read_models import PassengerDetail, ReservationDetail
from domain.reservation import Reservation
from persistence.departure_dao import DepartureDAO
from persistence.package_dao import PackageDAO
from persistence.progress_dao import ProgressDAO
from persistence.reservation_dao import ReservationDAO
from services.permissions import require_admin, require_client, require_session


def reserve(session, departure_id, passengers):
    """RF-11: el cliente reserva una salida para sus pasajeros [(nombre, documento), ...]."""
    require_client(session)
    if not passengers:
        raise ValueError("Debe indicar al menos un pasajero.")

    offer = DepartureDAO.find_offer(departure_id)
    if offer is None:
        raise ValueError("La salida no existe.")
    if offer.start_date < date.today().isoformat():
        raise ValueError("La salida ya comenzó y no admite reservas.")

    travelers = len(passengers)
    if travelers > offer.available_slots:
        raise ValueError(f"No hay cupos suficientes: quedan {offer.available_slots} "
                         f"y se solicitaron {travelers}.")

    reservation = Reservation(session["id"], departure_id, date.today().isoformat(), travelers,
                              offer.price_per_traveler, offer.price_per_traveler * travelers)
    for full_name, document in passengers:
        passenger = Passenger(None, full_name, document)
        if ReservationDAO.document_booked(departure_id, passenger.document_number):
            raise ValueError(f"El documento {passenger.document_number} ya tiene una reserva en esta salida.")
        reservation.add_passenger(passenger)  # valida duplicados dentro de la misma reserva
    reservation.validate_passengers()

    return ReservationDAO.create(reservation, PackageDAO.destination_ids(offer.package_id))


def list_my_reservations(session):
    """RF-12: el historial se filtra siempre por el usuario autenticado."""
    require_client(session)
    return ReservationDAO.list_rows(user_id=session["id"])


def list_all_reservations(session):
    require_admin(session)
    return ReservationDAO.list_rows()


def get_reservation_detail(session, reservation_id):
    """RF-12 / RF-14: reserva con sus pasajeros y el avance de cada uno.

    Un cliente solo ve sus propias reservas; para las ajenas la respuesta es la misma que
    para una reserva inexistente, de modo que no se revela su existencia.
    """
    require_session(session)
    row = ReservationDAO.find_row(reservation_id)
    if row is None or (session["role"] == "client" and row.user_id != session["id"]):
        raise ValueError("La reserva no existe.")
    detail = ReservationDetail(reservation=row)
    for passenger in ReservationDAO.list_passengers(reservation_id):
        stages = ProgressDAO.list_for_passenger(passenger.id)
        status = Passenger.trip_status([PassengerProgress(passenger.id, s.destination_id, status=s.status)
                                        for s in stages])
        detail.passengers.append(PassengerDetail(passenger.id, passenger.full_name,
                                                 passenger.document_number, status, stages))
    return detail


def cancel_reservation(session, reservation_id):
    """RF-15: el cliente cancela una reserva propia y los cupos vuelven a la salida."""
    require_client(session)
    reservation = ReservationDAO.find_by_id(reservation_id)
    if reservation is None or reservation.user_id != session["id"]:
        raise ValueError("La reserva no existe.")
    reservation.cancel()  # regla de dominio: no se cancela dos veces
    ReservationDAO.cancel(reservation_id)

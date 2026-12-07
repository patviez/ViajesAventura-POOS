from domain.passenger import Passenger
from domain.read_models import ReservationRow
from domain.reservation import Reservation
from persistence.base_dao import BaseDAO
from persistence.convert import to_float, to_iso

_ROW_SELECT = ("SELECT r.id, r.user_id, u.full_name, r.departure_id, p.name, d.start_date, d.end_date, "
               "r.reservation_date, r.travelers, r.price_per_traveler, r.total_paid, r.status "
               "FROM reservations r JOIN users u ON u.id = r.user_id "
               "JOIN package_departures d ON d.id = r.departure_id JOIN packages p ON p.id = d.package_id")


class ReservationDAO(BaseDAO):
    TABLE = "reservations"
    COLUMNS = ("id, user_id, departure_id, reservation_date, travelers, "
               "price_per_traveler, total_paid, status")
    LABEL = "la reserva"

    @staticmethod
    def _convert(row):
        return Reservation(id=row[0], user_id=row[1], departure_id=row[2],
                           reservation_date=to_iso(row[3]), travelers=row[4],
                           price_per_traveler=to_float(row[5]), total_paid=to_float(row[6]),
                           status=row[7])

    @staticmethod
    def _row(r):
        return ReservationRow(id=r[0], user_id=r[1], client_name=r[2], departure_id=r[3],
                              package_name=r[4], start_date=to_iso(r[5]), end_date=to_iso(r[6]),
                              reservation_date=to_iso(r[7]), travelers=r[8],
                              price_per_traveler=to_float(r[9]), total_paid=to_float(r[10]), status=r[11])

    @classmethod
    def create(cls, reservation, destination_ids):
        """RF-11: descuenta cupos, guarda la reserva, sus pasajeros y las etapas 'pendiente'.

        Todo ocurre en una transacción: si algo falla, los cupos no cambian. El descuento es una
        sola sentencia condicional, de modo que dos solicitudes simultáneas no sobrevenden la salida.
        """
        with cls.transaction() as tx:
            updated = tx.execute("UPDATE package_departures SET available_slots = available_slots - ? "
                                 "WHERE id = ? AND available_slots >= ?",
                                 (reservation.travelers, reservation.departure_id, reservation.travelers))
            if updated.rowcount != 1:
                raise ValueError("No hay cupos suficientes para esta salida.")
            reservation.id = tx.execute(
                "INSERT INTO reservations (user_id, departure_id, reservation_date, travelers, "
                "price_per_traveler, total_paid, status) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (reservation.user_id, reservation.departure_id, reservation.reservation_date,
                 reservation.travelers, reservation.price_per_traveler, reservation.total_paid,
                 reservation.status)).lastrowid
            for passenger in reservation.passengers:
                passenger.reservation_id = reservation.id
                passenger.id = tx.execute(
                    "INSERT INTO passengers (reservation_id, full_name, document_number) VALUES (?, ?, ?)",
                    (reservation.id, passenger.full_name, passenger.document_number)).lastrowid
                for destination_id in destination_ids:
                    tx.execute("INSERT INTO passenger_progress (passenger_id, destination_id, status) "
                               "VALUES (?, ?, 'pending')", (passenger.id, destination_id))
        return reservation

    @classmethod
    def cancel(cls, reservation_id):
        """RF-15: cancela y devuelve los cupos a la salida en la misma transacción."""
        with cls.transaction() as tx:
            rows = tx.query("SELECT departure_id, travelers FROM reservations "
                            "WHERE id = ? AND status = 'confirmed'", (reservation_id,))
            if not rows:
                raise ValueError("La reserva no existe o ya está cancelada.")
            departure_id, travelers = rows[0]
            changed = tx.execute("UPDATE reservations SET status = 'cancelled' "
                                 "WHERE id = ? AND status = 'confirmed'", (reservation_id,))
            if changed.rowcount != 1:
                raise ValueError("La reserva ya está cancelada.")
            tx.execute("UPDATE package_departures SET available_slots = available_slots + ? WHERE id = ?",
                       (travelers, departure_id))

    @classmethod
    def find_row(cls, reservation_id):
        rows = cls._query(_ROW_SELECT + " WHERE r.id = ?", (reservation_id,), "buscar la reserva")
        return cls._row(rows[0]) if rows else None

    @classmethod
    def list_rows(cls, user_id=None):
        """RF-12: con user_id devuelve solo las reservas de ese cliente; sin él, todas (administrador)."""
        sql, params = _ROW_SELECT, ()
        if user_id is not None:
            sql, params = sql + " WHERE r.user_id = ?", (user_id,)
        sql += " ORDER BY r.reservation_date DESC, r.id DESC"
        return [cls._row(r) for r in cls._query(sql, params, "listar las reservas")]

    @classmethod
    def list_passengers(cls, reservation_id):
        sql = ("SELECT id, reservation_id, full_name, document_number FROM passengers "
               "WHERE reservation_id = ? ORDER BY id")
        return [Passenger(id=r[0], reservation_id=r[1], full_name=r[2], document_number=r[3])
                for r in cls._query(sql, (reservation_id,), "listar los pasajeros")]

    @classmethod
    def document_booked(cls, departure_id, document_number):
        """¿Ya hay una reserva confirmada de ese documento en la misma salida?"""
        sql = ("SELECT COUNT(*) FROM passengers ps JOIN reservations r ON r.id = ps.reservation_id "
               "WHERE r.departure_id = ? AND r.status = 'confirmed' AND ps.document_number = ?")
        return cls._query(sql, (departure_id, document_number), "validar el pasajero")[0][0] > 0

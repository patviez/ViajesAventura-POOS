from domain.passenger import Passenger
from domain.progress import PassengerProgress
from domain.read_models import PassengerRow, ProgressRow
from persistence.base_dao import BaseDAO
from persistence.convert import to_iso


class ProgressDAO(BaseDAO):
    TABLE = "passenger_progress"
    COLUMNS = "id, passenger_id, destination_id, status, registered_date, registered_by"
    LABEL = "el avance del viaje"

    @staticmethod
    def _convert(row):
        return PassengerProgress(id=row[0], passenger_id=row[1], destination_id=row[2],
                                 status=row[3], registered_date=to_iso(row[4]), registered_by=row[5])

    @classmethod
    def find(cls, passenger_id, destination_id):
        found = cls._list_where("passenger_id = ? AND destination_id = ?",
                                (passenger_id, destination_id), "buscar la etapa")
        return found[0] if found else None

    @classmethod
    def update(cls, progress):
        sql = ("UPDATE passenger_progress SET status = ?, registered_date = ?, registered_by = ? "
               "WHERE id = ?")
        rowcount, _ = cls._write(sql, (progress.status, progress.registered_date,
                                       progress.registered_by, progress.id), "registrar el avance")
        return rowcount > 0

    @classmethod
    def list_for_passenger(cls, passenger_id):
        """RF-14: etapas del pasajero en el orden del itinerario, con fecha y responsable."""
        sql = ("SELECT pp.destination_id, d.name, pd.visit_order, pp.status, pp.registered_date, u.full_name "
               "FROM passenger_progress pp "
               "JOIN passengers ps ON ps.id = pp.passenger_id "
               "JOIN reservations r ON r.id = ps.reservation_id "
               "JOIN package_departures dep ON dep.id = r.departure_id "
               "JOIN package_destinations pd ON pd.package_id = dep.package_id "
               "AND pd.destination_id = pp.destination_id "
               "JOIN destinations d ON d.id = pp.destination_id "
               "LEFT JOIN users u ON u.id = pp.registered_by "
               "WHERE pp.passenger_id = ? ORDER BY pd.visit_order")
        return [ProgressRow(destination_id=r[0], destination_name=r[1], visit_order=r[2], status=r[3],
                            registered_date=to_iso(r[4]), registered_by_name=r[5])
                for r in cls._query(sql, (passenger_id,), "consultar el avance")]

    @classmethod
    def passenger_report(cls, package_id=None, date_from=None, date_to=None):
        """RF-16: pasajeros de reservas confirmadas, con su estado de viaje derivado de sus etapas."""
        sql = ("SELECT ps.id, ps.full_name, ps.document_number, r.id, p.name, dep.start_date, "
               "dep.end_date, pp.status "
               "FROM passengers ps JOIN reservations r ON r.id = ps.reservation_id "
               "JOIN package_departures dep ON dep.id = r.departure_id "
               "JOIN packages p ON p.id = dep.package_id "
               "JOIN passenger_progress pp ON pp.passenger_id = ps.id "
               "WHERE r.status = 'confirmed'")
        params = []
        if package_id is not None:
            sql += " AND p.id = ?"
            params.append(package_id)
        if date_from is not None:
            sql += " AND dep.start_date >= ?"
            params.append(date_from)
        if date_to is not None:
            sql += " AND dep.start_date <= ?"
            params.append(date_to)
        sql += " ORDER BY dep.start_date, p.name, ps.id"
        passengers, statuses = {}, {}
        for r in cls._query(sql, tuple(params), "consultar los pasajeros"):
            passengers.setdefault(r[0], r[:7])
            statuses.setdefault(r[0], []).append(PassengerProgress(r[0], 0, status=r[7]))
        return [PassengerRow(passenger_id=pid, full_name=p[1], document_number=p[2], reservation_id=p[3],
                             package_name=p[4], start_date=to_iso(p[5]), end_date=to_iso(p[6]),
                             trip_status=Passenger.trip_status(statuses[pid]))
                for pid, p in passengers.items()]

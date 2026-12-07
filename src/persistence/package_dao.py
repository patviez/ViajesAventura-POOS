from domain.destination import Destination
from domain.package import Package
from persistence.base_dao import BaseDAO

_DEST_COLUMNS = "d.id, d.name, d.description, d.activities, d.base_cost, d.active"
_HAS_RESERVATIONS = ("SELECT COUNT(*) FROM reservations r JOIN package_departures dep "
                     "ON dep.id = r.departure_id WHERE dep.package_id = ?")


class PackageDAO(BaseDAO):
    TABLE = "packages"
    COLUMNS = "id, name"
    LABEL = "el paquete"

    @staticmethod
    def _convert(row):
        return Package(id=row[0], name=row[1])

    @classmethod
    def _destinations_of(cls, package_id):
        sql = (f"SELECT {_DEST_COLUMNS} FROM package_destinations pd "
               "JOIN destinations d ON d.id = pd.destination_id "
               "WHERE pd.package_id = ? ORDER BY pd.visit_order")
        rows = cls._query(sql, (package_id,), "consultar el itinerario del paquete")
        return [Destination(id=r[0], name=r[1], description=r[2], activities=r[3],
                            base_cost=r[4], active=bool(r[5])) for r in rows]

    @classmethod
    def find_with_destinations(cls, package_id):
        package = cls.find_by_id(package_id)
        if package is not None:
            package.destinations = cls._destinations_of(package_id)
        return package

    @classmethod
    def list_with_destinations(cls):
        packages = cls.list_all()
        for package in packages:
            package.destinations = cls._destinations_of(package.id)
        return packages

    @classmethod
    def find_by_name(cls, name):
        found = cls._list_where("LOWER(name) = LOWER(?)", (name,), "buscar el paquete por nombre")
        return found[0] if found else None

    @classmethod
    def destination_ids(cls, package_id):
        sql = "SELECT destination_id FROM package_destinations WHERE package_id = ? ORDER BY visit_order"
        return [r[0] for r in cls._query(sql, (package_id,), "consultar el itinerario del paquete")]

    @staticmethod
    def _insert_itinerary(tx, package):
        for order, destination in enumerate(package.destinations, start=1):
            tx.execute("INSERT INTO package_destinations (package_id, destination_id, visit_order) "
                       "VALUES (?, ?, ?)", (package.id, destination.id, order))

    @classmethod
    def insert(cls, package):
        """Guarda el paquete y su itinerario en una sola transacción (RF-05)."""
        with cls.transaction() as tx:
            package.id = tx.execute("INSERT INTO packages (name) VALUES (?)", (package.name,)).lastrowid
            cls._insert_itinerary(tx, package)
        return package

    @classmethod
    def update(cls, package):
        """Renombra y reemplaza el itinerario, solo si el paquete no tiene reservas (RF-07)."""
        with cls.transaction() as tx:
            if tx.query(_HAS_RESERVATIONS, (package.id,))[0][0] > 0:
                raise ValueError("No se puede modificar: el paquete tiene reservas.")
            tx.execute("UPDATE packages SET name = ? WHERE id = ?", (package.name, package.id))
            tx.execute("DELETE FROM package_destinations WHERE package_id = ?", (package.id,))
            cls._insert_itinerary(tx, package)
        return package

    @classmethod
    def delete_with_departures(cls, package_id):
        """Elimina paquete, itinerario y salidas, solo si no tiene reservas (RF-07)."""
        with cls.transaction() as tx:
            if tx.query(_HAS_RESERVATIONS, (package_id,))[0][0] > 0:
                raise ValueError("No se puede eliminar: el paquete tiene reservas.")
            tx.execute("DELETE FROM package_departures WHERE package_id = ?", (package_id,))
            tx.execute("DELETE FROM package_destinations WHERE package_id = ?", (package_id,))
            return tx.execute("DELETE FROM packages WHERE id = ?", (package_id,)).rowcount > 0

    @classmethod
    def has_reservations(cls, package_id):
        return cls._query(_HAS_RESERVATIONS, (package_id,), "consultar las reservas del paquete")[0][0] > 0

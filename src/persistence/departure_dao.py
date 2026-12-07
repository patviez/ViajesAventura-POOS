from domain.package_departure import PackageDeparture
from domain.read_models import OfferRow
from persistence.base_dao import BaseDAO
from persistence.convert import to_float, to_iso

_OFFER_SELECT = ("SELECT d.id, p.id, p.name, d.start_date, d.end_date, d.total_slots, "
                 "d.available_slots, d.price_per_traveler "
                 "FROM package_departures d JOIN packages p ON p.id = d.package_id")


class DepartureDAO(BaseDAO):
    TABLE = "package_departures"
    COLUMNS = "id, package_id, start_date, end_date, total_slots, available_slots, price_per_traveler"
    LABEL = "la salida"

    @staticmethod
    def _convert(row):
        return PackageDeparture(id=row[0], package_id=row[1], start_date=to_iso(row[2]),
                                end_date=to_iso(row[3]), total_slots=row[4],
                                available_slots=row[5], price_per_traveler=to_float(row[6]))

    @classmethod
    def insert(cls, departure):
        sql = ("INSERT INTO package_departures (package_id, start_date, end_date, total_slots, "
               "available_slots, price_per_traveler) VALUES (?, ?, ?, ?, ?, ?)")
        params = (departure.package_id, departure.start_date, departure.end_date,
                  departure.total_slots, departure.available_slots, departure.price_per_traveler)
        _, departure.id = cls._write(sql, params, "programar la salida")
        return departure

    @classmethod
    def list_for_package(cls, package_id):
        return cls._list_where("package_id = ?", (package_id,), "listar las salidas", order="start_date")

    @classmethod
    def _itineraries(cls):
        sql = ("SELECT pd.package_id, d.name FROM package_destinations pd "
               "JOIN destinations d ON d.id = pd.destination_id ORDER BY pd.package_id, pd.visit_order")
        result = {}
        for package_id, name in cls._query(sql, (), "consultar los itinerarios"):
            result.setdefault(package_id, []).append(name)
        return result

    @classmethod
    def _offers(cls, rows):
        itineraries = cls._itineraries()
        return [OfferRow(departure_id=r[0], package_id=r[1], package_name=r[2],
                         itinerary=" → ".join(itineraries.get(r[1], [])), start_date=to_iso(r[3]),
                         end_date=to_iso(r[4]), total_slots=r[5], available_slots=r[6],
                         price_per_traveler=to_float(r[7])) for r in rows]

    @classmethod
    def list_offers(cls, from_date, package_id=None):
        """RF-08: salidas que aún no comienzan; las agotadas se incluyen y se muestran como no disponibles."""
        sql, params = _OFFER_SELECT + " WHERE d.start_date >= ?", [from_date]
        if package_id is not None:
            sql += " AND p.id = ?"
            params.append(package_id)
        sql += " ORDER BY d.start_date, p.name, d.id"
        return cls._offers(cls._query(sql, tuple(params), "consultar la disponibilidad"))

    @classmethod
    def find_offer(cls, departure_id):
        rows = cls._query(_OFFER_SELECT + " WHERE d.id = ?", (departure_id,), "buscar la salida")
        return cls._offers(rows)[0] if rows else None

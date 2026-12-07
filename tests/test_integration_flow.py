import os
import sys
import tempfile
import unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


def day(offset):
    return (date.today() + timedelta(days=offset)).isoformat()


class IntegrationBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["DB_ENGINE"] = "sqlite"
        os.environ["DB_NAME"] = os.path.join(self.tmp.name, "flow.db")
        from persistence.create_db import create_tables
        from services import auth, destination_service, package_service, progress_service, reservation_service
        create_tables()
        auth.reset_login_attempts()
        self.auth, self.dest, self.pkg = auth, destination_service, package_service
        self.prog, self.res = progress_service, reservation_service
        auth.create_admin("Admin", "admin@va.cl", "admin-segura-1")
        auth.register_client("Ana Pérez", "ana@correo.cl", "clave-segura-1")
        auth.register_client("Pedro Soto", "pedro@correo.cl", "clave-segura-2")
        self.admin = auth.authenticate("admin@va.cl", "admin-segura-1")
        self.ana = auth.authenticate("ana@correo.cl", "clave-segura-1")
        self.pedro = auth.authenticate("pedro@correo.cl", "clave-segura-2")

    def tearDown(self):
        self.tmp.cleanup()

    def prepare_offer(self, slots=3, offset=30):
        """El administrador prepara destinos, un paquete de 3 etapas y una salida."""
        ids = [self.dest.create_destination(self.admin, n, "d", "a", c).id
               for n, c in (("Santiago", 100000), ("Buenos Aires", 150000), ("Mendoza", 180000))]
        package = self.pkg.create_package(self.admin, "Cono Sur", ids)
        departure = self.pkg.schedule_departure(self.admin, package.id, day(offset), day(offset + 7), slots)
        return ids, package, departure

    def passengers(self, n, start=1):
        return [(f"Pasajero {i}", f"1000000{i}") for i in range(start, start + n)]


class FullFlowTest(IntegrationBase):
    def test_complete_journey_and_restart(self):
        ids, package, departure = self.prepare_offer()
        self.assertEqual(package.calculate_total_cost(), 430000)
        self.assertEqual(departure.price_per_traveler, 430000)  # RF-06: precio = costo total

        reservation = self.res.reserve(self.ana, departure.id, [("Ana Pérez", "11.111.111-1"),
                                                                ("Luis Pérez", "22.222.222-2")])
        self.assertEqual(reservation.total_paid, 860000)

        detail = self.res.get_reservation_detail(self.ana, reservation.id)
        self.assertEqual(len(detail.passengers), 2)
        self.assertEqual([s.destination_name for s in detail.passengers[0].stages],
                         ["Santiago", "Buenos Aires", "Mendoza"])
        self.assertEqual(detail.passengers[0].trip_status, "pending")

        passenger_id = detail.passengers[0].passenger_id
        self.prog.register_progress(self.admin, reservation.id, passenger_id, ids[0], "completed")
        self.prog.register_progress(self.admin, reservation.id, passenger_id, ids[1], "in_progress", day(0))

        # el cliente consulta el avance de su propia reserva
        mine = self.res.get_reservation_detail(self.ana, reservation.id).passengers[0]
        self.assertEqual(mine.trip_status, "traveling")
        self.assertEqual([s.status for s in mine.stages], ["completed", "in_progress", "pending"])
        self.assertEqual(mine.stages[0].registered_by_name, "Admin")

        # reinicio: se descartan los módulos y se vuelve a leer desde la base de datos
        for name in [m for m in sys.modules if m.startswith(("services", "persistence", "domain"))]:
            del sys.modules[name]
        from services import auth as fresh_auth
        from services import reservation_service as fresh_res
        ana = fresh_auth.authenticate("ana@correo.cl", "clave-segura-1")
        history = fresh_res.list_my_reservations(ana)
        self.assertEqual([(r.id, r.status, r.travelers) for r in history], [(reservation.id, "confirmed", 2)])
        again = fresh_res.get_reservation_detail(ana, reservation.id).passengers[0]
        self.assertEqual([s.status for s in again.stages], ["completed", "in_progress", "pending"])


class SlotsTest(IntegrationBase):
    def test_three_slots_scenario(self):  # Ana 2 -> ok, Pedro 2 -> rechazo, luego 1 -> ok
        _, _, departure = self.prepare_offer(slots=3)
        self.res.reserve(self.ana, departure.id, self.passengers(2))
        with self.assertRaises(ValueError):
            self.res.reserve(self.pedro, departure.id, self.passengers(2, start=5))
        offer = self.pkg.list_offers(self.ana)[0]
        self.assertEqual(offer.available_slots, 1)           # el rechazo no cambia los cupos
        self.assertEqual(self.res.list_my_reservations(self.pedro), [])
        self.res.reserve(self.pedro, departure.id, self.passengers(1, start=5))
        offer = self.pkg.list_offers(self.ana)[0]
        self.assertEqual((offer.available_slots, offer.is_available), (0, False))
        self.assertIn("NO DISPONIBLE", str(offer))
        with self.assertRaises(ValueError):
            self.res.reserve(self.ana, departure.id, self.passengers(1, start=8))

    def test_slots_are_independent_per_departure(self):
        _, package, first = self.prepare_offer(slots=2, offset=30)
        second = self.pkg.schedule_departure(self.admin, package.id, day(60), day(67), 2)
        self.res.reserve(self.ana, first.id, self.passengers(2))
        slots = {o.departure_id: o.available_slots for o in self.pkg.list_offers(self.ana)}
        self.assertEqual(slots, {first.id: 0, second.id: 2})

    def test_cancel_returns_slots_once(self):
        _, _, departure = self.prepare_offer(slots=3)
        reservation = self.res.reserve(self.ana, departure.id, self.passengers(2))
        self.res.cancel_reservation(self.ana, reservation.id)
        self.assertEqual(self.pkg.list_offers(self.ana)[0].available_slots, 3)
        with self.assertRaises(ValueError):
            self.res.cancel_reservation(self.ana, reservation.id)
        self.assertEqual(self.pkg.list_offers(self.ana)[0].available_slots, 3)  # no se devuelve dos veces
        self.assertEqual(self.res.list_my_reservations(self.ana)[0].status, "cancelled")

    def test_failed_reservation_rolls_back_everything(self):
        from domain.reservation import Reservation
        from domain.passenger import Passenger
        from persistence.base_dao import DatabaseError
        from persistence.reservation_dao import ReservationDAO
        _, _, departure = self.prepare_offer(slots=3)
        reservation = Reservation(self.ana["id"], departure.id, day(0), 2, 430000, 860000)
        for p in self.passengers(2):
            reservation.add_passenger(Passenger(None, *p))
        with self.assertRaises(DatabaseError):  # etapa inexistente: viola la clave foránea
            ReservationDAO.create(reservation, [999])
        self.assertEqual(self.pkg.list_offers(self.ana)[0].available_slots, 3)
        self.assertEqual(self.res.list_my_reservations(self.ana), [])

    def test_reservation_validations(self):
        _, _, departure = self.prepare_offer()
        with self.assertRaises(ValueError):
            self.res.reserve(self.ana, departure.id, [])                      # sin pasajeros
        with self.assertRaises(ValueError):
            self.res.reserve(self.ana, 999, self.passengers(1))               # salida inexistente
        with self.assertRaises(ValueError):
            self.res.reserve(self.ana, departure.id, [("A", "123")])          # datos inválidos
        with self.assertRaises(ValueError):                                   # documento repetido
            self.res.reserve(self.ana, departure.id, [("Uno Dos", "55555555"), ("Tres Cuatro", "55555555")])
        self.res.reserve(self.ana, departure.id, [("Uno Dos", "55555555")])
        with self.assertRaises(ValueError):                                   # ya reservado en la salida
            self.res.reserve(self.pedro, departure.id, [("Uno Dos", "55555555")])
        self.assertEqual(self.pkg.list_offers(self.ana)[0].available_slots, 2)


class PermissionsTest(IntegrationBase):
    def test_roles_are_enforced_by_services(self):
        _, package, departure = self.prepare_offer()
        reservation = self.res.reserve(self.ana, departure.id, self.passengers(1))
        for action in (lambda: self.pkg.create_package(self.ana, "X", [1, 2]),
                       lambda: self.pkg.schedule_departure(self.ana, package.id, day(40), day(45), 5),
                       lambda: self.pkg.list_packages(self.ana),
                       lambda: self.res.list_all_reservations(self.ana),
                       lambda: self.prog.register_progress(self.ana, reservation.id, 1, 1, "completed"),
                       lambda: self.prog.passengers_report(self.ana),
                       lambda: self.res.reserve(self.admin, departure.id, self.passengers(1, 7)),
                       lambda: self.res.list_my_reservations(self.admin),
                       lambda: self.res.cancel_reservation(self.admin, reservation.id),
                       lambda: self.pkg.list_offers(None),
                       lambda: self.res.list_my_reservations({"role": "admin", "id": "1"})):
            with self.assertRaises(PermissionError):
                action()

    def test_client_only_sees_own_reservations(self):
        _, _, departure = self.prepare_offer()
        mine = self.res.reserve(self.ana, departure.id, self.passengers(1))
        theirs = self.res.reserve(self.pedro, departure.id, self.passengers(1, start=4))
        self.assertEqual([r.id for r in self.res.list_my_reservations(self.ana)], [mine.id])
        with self.assertRaises(ValueError):
            self.res.get_reservation_detail(self.ana, theirs.id)
        with self.assertRaises(ValueError):
            self.res.cancel_reservation(self.ana, theirs.id)
        self.assertEqual(len(self.res.list_all_reservations(self.admin)), 2)
        self.assertEqual(self.res.get_reservation_detail(self.admin, theirs.id).reservation.client_name, "Pedro Soto")

    def test_login_lockout_and_neutral_failures(self):
        self.assertIsNone(self.auth.authenticate("ana@correo.cl", "incorrecta-1"))
        self.assertIsNone(self.auth.authenticate("nadie@correo.cl", "incorrecta-1"))
        self.assertIsNone(self.auth.authenticate("no-es-correo", "x"))
        self.assertIsNone(self.auth.authenticate("ana@correo.cl", ""))
        for _ in range(self.auth.MAX_FAILED_ATTEMPTS - 1):
            self.auth.authenticate("ana@correo.cl", "incorrecta-1")
        with self.assertRaises(PermissionError):  # ahora está bloqueada, incluso con la clave correcta
            self.auth.authenticate("ana@correo.cl", "clave-segura-1")
        self.auth.reset_login_attempts()
        self.assertIsNotNone(self.auth.authenticate("ana@correo.cl", "clave-segura-1"))

    def test_sql_injection_attempts_do_not_alter_queries(self):  # RNF-06
        attack = "' OR 1=1 --"
        self.assertIsNone(self.auth.authenticate(attack, "clave-segura-1"))
        self.assertIsNone(self.auth.authenticate("ana@correo.cl' OR '1'='1", attack))
        created = self.dest.create_destination(self.admin, attack, "d", "a", 10)  # se guarda como texto
        self.assertEqual(self.dest.get_destination(self.admin, created.id).name, attack)
        self.assertEqual(len(self.dest.list_destinations(self.admin)), 1)

    def test_passwords_are_stored_hashed(self):
        from persistence.user_dao import UserDAO
        stored = UserDAO.find_by_email("ana@correo.cl").password_hash
        self.assertNotIn("clave-segura-1", stored)
        self.assertTrue(stored.startswith("$2"))


class PackageRulesTest(IntegrationBase):
    def test_package_validations(self):  # RF-05
        a = self.dest.create_destination(self.admin, "A", "d", "a", 100).id
        b = self.dest.create_destination(self.admin, "B", "d", "a", 200).id
        c = self.dest.create_destination(self.admin, "C", "d", "a", 300).id
        self.dest.retire_destination(self.admin, c)
        for args in (("Uno", [a]), ("Retirado", [a, c]), ("Repetido", [a, a]), ("Fantasma", [a, 999]),
                     ("", [a, b])):
            with self.assertRaises(ValueError):
                self.pkg.create_package(self.admin, *args)
        package = self.pkg.create_package(self.admin, "Ok", [b, a])
        self.assertEqual([d.name for d in self.pkg.get_package(self.admin, package.id).destinations], ["B", "A"])
        with self.assertRaises(ValueError):
            self.pkg.create_package(self.admin, "ok", [a, b])  # nombre repetido

    def test_departure_validations(self):  # RF-17
        _, package, _ = self.prepare_offer()
        for args in ((day(40), day(35), 5), (day(-5), day(5), 5), (day(40), day(45), 0), ("2026-13-01", day(45), 5)):
            with self.assertRaises(ValueError):
                self.pkg.schedule_departure(self.admin, package.id, *args)

    def test_package_with_reservations_cannot_change(self):  # RF-07
        ids, package, departure = self.prepare_offer()
        free = self.pkg.create_package(self.admin, "Libre", ids[:2])
        self.pkg.update_package(self.admin, free.id, "Libre 2", [ids[2], ids[0]])
        self.pkg.delete_package(self.admin, free.id)
        self.res.reserve(self.ana, departure.id, self.passengers(1))
        with self.assertRaises(ValueError):
            self.pkg.update_package(self.admin, package.id, "Nuevo nombre")
        with self.assertRaises(ValueError):
            self.pkg.delete_package(self.admin, package.id)

    def test_retired_destination_keeps_history(self):  # RF-03
        ids, package, departure = self.prepare_offer()
        self.res.reserve(self.ana, departure.id, self.passengers(1))
        self.dest.retire_destination(self.admin, ids[0])
        self.assertEqual(self.pkg.list_offers(self.ana)[0].itinerary, "Santiago → Buenos Aires → Mendoza")
        detail = self.res.get_reservation_detail(self.ana, self.res.list_my_reservations(self.ana)[0].id)
        self.assertEqual(len(detail.passengers[0].stages), 3)


class ProgressRulesTest(IntegrationBase):
    def test_progress_rules_and_report(self):  # RF-13, RF-14, RF-16
        ids, package, departure = self.prepare_offer(slots=6)
        r1 = self.res.reserve(self.ana, departure.id, self.passengers(2))
        r2 = self.res.reserve(self.pedro, departure.id, self.passengers(1, start=4))
        p1, p2 = [p.passenger_id for p in self.res.get_reservation_detail(self.admin, r1.id).passengers]
        p3 = self.res.get_reservation_detail(self.admin, r2.id).passengers[0].passenger_id

        rows, counts = self.prog.passengers_report(self.admin, package.id)
        self.assertEqual(counts, {"pending": 3, "traveling": 0, "finished": 0})

        for destination in ids:                                   # p1 completa las 3 etapas
            self.prog.register_progress(self.admin, r1.id, p1, destination, "completed", day(0))
        self.prog.register_progress(self.admin, r1.id, p2, ids[0], "in_progress")   # p2 viajando

        rows, counts = self.prog.passengers_report(self.admin, package.id)
        self.assertEqual(counts, {"pending": 1, "traveling": 1, "finished": 1})
        only = self.prog.passengers_report(self.admin, status="finished")[0]
        self.assertEqual([r.passenger_id for r in only], [p1])
        self.assertEqual(self.prog.passengers_report(self.admin, date_from=day(100))[0], [])
        self.assertEqual(len(self.prog.passengers_report(self.admin, date_from=day(29), date_to=day(31))[0]), 3)

        with self.assertRaises(ValueError):                       # no se retrocede una etapa completada
            self.prog.register_progress(self.admin, r1.id, p1, ids[0], "in_progress")
        with self.assertRaises(ValueError):                       # fecha futura
            self.prog.register_progress(self.admin, r1.id, p2, ids[1], "completed", day(3))
        with self.assertRaises(ValueError):                       # pasajero de otra reserva
            self.prog.register_progress(self.admin, r1.id, p3, ids[0], "completed")
        with self.assertRaises(ValueError):                       # etapa que no es del viaje
            self.prog.register_progress(self.admin, r1.id, p2, 999, "completed")
        with self.assertRaises(ValueError):                       # estado no permitido
            self.prog.register_progress(self.admin, r1.id, p2, ids[1], "pending")
        for bad in (dict(date_from="31-12-2026"), dict(date_from=day(5), date_to=day(1)), dict(status="x"),
                    dict(package_id=999)):
            with self.assertRaises(ValueError):
                self.prog.passengers_report(self.admin, **bad)

    def test_cancelled_reservation_is_excluded(self):
        ids, package, departure = self.prepare_offer()
        reservation = self.res.reserve(self.ana, departure.id, self.passengers(1))
        passenger = self.res.get_reservation_detail(self.admin, reservation.id).passengers[0].passenger_id
        self.res.cancel_reservation(self.ana, reservation.id)
        self.assertEqual(self.prog.passengers_report(self.admin)[1], {"pending": 0, "traveling": 0, "finished": 0})
        with self.assertRaises(ValueError):
            self.prog.register_progress(self.admin, reservation.id, passenger, ids[0], "completed")


if __name__ == "__main__":
    unittest.main()

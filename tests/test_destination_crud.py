import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))


class DestinationCrudTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["DB_ENGINE"] = "sqlite"
        os.environ["DB_NAME"] = os.path.join(self.tmp.name, "crud.db")
        from persistence.create_db import create_tables
        from services import destination_service
        from services.auth import authenticate, create_admin, register_client
        create_tables()
        create_admin("Admin", "admin@va.cl", "admin-segura-1")
        register_client("Ana Pérez", "ana@correo.cl", "clave-segura-1")
        self.svc = destination_service
        self.admin = authenticate("admin@va.cl", "admin-segura-1")
        self.client = authenticate("ana@correo.cl", "clave-segura-1")

    def tearDown(self):
        self.tmp.cleanup()

    def _create_three(self):
        return [self.svc.create_destination(self.admin, *data) for data in (
            ("Santiago", "Capital", "City tour", 120000),
            ("Buenos Aires", "Capital cultural", "Tango", 150000),
            ("Mendoza", "Vinos", "Rafting", 180000))]

    def test_create_and_list_three_destinations(self):  # RF-01, RF-04
        created = self._create_three()
        self.assertEqual([d.id for d in created], [1, 2, 3])
        names = [d.name for d in self.svc.list_destinations(self.admin)]
        self.assertEqual(names, ["Santiago", "Buenos Aires", "Mendoza"])

    def test_update_keeps_other_data_and_state(self):  # RF-02
        mendoza = self._create_three()[2]
        self.svc.update_destination(self.admin, mendoza.id, "Mendoza", "Vinos", "Rafting", 195000)
        stored = self.svc.get_destination(self.admin, mendoza.id)
        self.assertEqual(stored.base_cost, 195000)
        self.assertTrue(stored.active)

    def test_invalid_data_is_rejected(self):  # RNF-05
        for args in (("  ", "d", "a", 10), ("X", "d", "a", -1), ("X", "d", "a", "abc"),
                     ("X", "d", "a", "nan"), ("X" * 81, "d", "a", 10)):
            with self.assertRaises(ValueError):
                self.svc.create_destination(self.admin, *args)
        self.assertEqual(self.svc.list_destinations(self.admin), [])

    def test_duplicate_name_is_rejected_ignoring_case(self):
        self._create_three()
        with self.assertRaises(ValueError):
            self.svc.create_destination(self.admin, "SANTIAGO", "d", "a", 10)
        with self.assertRaises(ValueError):  # al modificar tampoco se puede repetir
            self.svc.update_destination(self.admin, 2, "santiago", "d", "a", 10)

    def test_unknown_id_is_rejected(self):
        for action in (lambda: self.svc.update_destination(self.admin, 99, "X", "d", "a", 1),
                       lambda: self.svc.delete_destination(self.admin, 99),
                       lambda: self.svc.retire_destination(self.admin, 99)):
            with self.assertRaises(ValueError):
                action()

    def test_delete_unused_destination(self):  # RF-03
        santiago = self._create_three()[0]
        self.assertTrue(self.svc.delete_destination(self.admin, santiago.id))
        self.assertEqual(len(self.svc.list_destinations(self.admin)), 2)

    def test_destination_in_package_cannot_be_deleted_but_can_be_retired(self):  # RF-03
        from persistence.destination_dao import DestinationDAO
        santiago = self._create_three()[0]
        DestinationDAO._write("INSERT INTO packages (name) VALUES (?)", ("Cono Sur",), "crear paquete")
        DestinationDAO._write("INSERT INTO package_destinations (package_id, destination_id, "
                              "visit_order) VALUES (1, ?, 1)", (santiago.id,), "vincular")
        with self.assertRaises(ValueError):
            self.svc.delete_destination(self.admin, santiago.id)
        self.svc.retire_destination(self.admin, santiago.id)
        stored = self.svc.get_destination(self.admin, santiago.id)
        self.assertFalse(stored.active)
        self.assertTrue(DestinationDAO.is_in_package(santiago.id))  # el vínculo se conserva
        with self.assertRaises(ValueError):
            self.svc.retire_destination(self.admin, santiago.id)

    def test_client_cannot_use_crud(self):  # RNF-08
        for action in (lambda: self.svc.list_destinations(self.client),
                       lambda: self.svc.create_destination(self.client, "X", "d", "a", 1),
                       lambda: self.svc.delete_destination(self.client, 1)):
            with self.assertRaises(PermissionError):
                action()
        with self.assertRaises(PermissionError):
            self.svc.list_destinations(None)

    def test_data_persists_after_restart(self):
        self._create_three()
        self.svc.retire_destination(self.admin, 2)
        # "reinicio": se descartan las clases importadas y se vuelve a leer desde el archivo
        for module in [m for m in sys.modules if m.startswith(("services", "persistence", "domain"))]:
            del sys.modules[module]
        from services import destination_service as fresh
        from services.auth import authenticate
        admin = authenticate("admin@va.cl", "admin-segura-1")
        stored = fresh.list_destinations(admin)
        self.assertEqual([(d.name, d.active) for d in stored],
                         [("Santiago", True), ("Buenos Aires", False), ("Mendoza", True)])


if __name__ == "__main__":
    unittest.main()

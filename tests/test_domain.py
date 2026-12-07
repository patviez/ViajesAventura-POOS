import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from domain.destination import Destination
from domain.package import Package
from domain.package_departure import PackageDeparture
from domain.passenger import Passenger
from domain.progress import PassengerProgress
from domain.reservation import Reservation


def _destination(name, cost, id=None):
    return Destination(name, "d", "a", cost, id=id)


class DomainTest(unittest.TestCase):
    def test_package_cost_is_sum_of_destinations(self):  # RF-06
        package = Package("Norte")
        package.add_destination(_destination("A", 100, 1))
        package.add_destination(_destination("B", 150, 2))
        self.assertEqual(package.calculate_total_cost(), 250)

    def test_package_needs_two_destinations(self):  # RF-05
        package = Package("Norte")
        package.add_destination(_destination("A", 100, 1))
        with self.assertRaises(ValueError):
            package.validate_itinerary()

    def test_retired_destination_cannot_join_new_package(self):  # RF-03
        destination = _destination("A", 100, 1)
        destination.retire()
        with self.assertRaises(ValueError):
            Package("Norte").add_destination(destination)

    def test_departure_rejects_end_before_start(self):  # RF-17
        with self.assertRaises(ValueError):
            PackageDeparture(1, "2026-12-10", "2026-12-01", 5, 250)
        with self.assertRaises(ValueError):
            PackageDeparture(1, "2026-12-01", "2026-12-10", 0, 250)

    def test_same_package_has_independent_slots_per_departure(self):  # RF-08
        dec = PackageDeparture(1, "2026-12-01", "2026-12-10", 3, 250)
        jan = PackageDeparture(1, "2027-01-01", "2027-01-10", 3, 250)
        dec.reserve_slots(3)
        self.assertFalse(dec.is_available())
        self.assertTrue(jan.is_available())

    def test_three_slots_scenario(self):  # mini desafío: Ana 2, Pedro 2, luego 1
        departure = PackageDeparture(1, "2026-12-01", "2026-12-10", 3, 250)
        departure.reserve_slots(2)
        with self.assertRaises(ValueError):
            departure.reserve_slots(2)
        self.assertEqual(departure.available_slots, 1)  # rechazo no cambia cupos
        departure.reserve_slots(1)
        self.assertEqual(departure.available_slots, 0)

    def test_release_slots_on_cancel(self):  # RF-15
        departure = PackageDeparture(1, "2026-12-01", "2026-12-10", 3, 250)
        departure.reserve_slots(2)
        departure.release_slots(2)
        self.assertEqual(departure.available_slots, 3)

    def test_reservation_total_and_validation(self):  # RF-11
        reservation = Reservation(1, 1, "2026-11-25", 3, 250, 750)
        self.assertEqual(reservation.calculate_total(), 750)
        with self.assertRaises(ValueError):
            Reservation(1, 1, "2026-11-25", 0, 250, 0)

    def test_reservation_requires_one_passenger_per_traveler(self):  # RF-11
        reservation = Reservation(1, 1, "2026-11-25", 2, 250, 500)
        reservation.add_passenger(Passenger(1, "Ana Pérez", "11.111.111-1"))
        with self.assertRaises(ValueError):
            reservation.validate_passengers()
        with self.assertRaises(ValueError):
            reservation.add_passenger(Passenger(1, "Otra", "11.111.111-1"))
        reservation.add_passenger(Passenger(1, "Pedro Soto", "22.222.222-2"))
        reservation.validate_passengers()

    def test_cancel_twice_is_rejected(self):  # RF-15
        reservation = Reservation(1, 1, "2026-11-25", 1, 250, 250)
        reservation.cancel()
        with self.assertRaises(ValueError):
            reservation.cancel()

    def test_progress_complete_requires_date(self):  # RF-13
        progress = PassengerProgress(1, 1)
        progress.start("2026-12-02", 1)
        self.assertEqual(progress.status, "in_progress")
        with self.assertRaises(ValueError):
            progress.complete("", 1)
        progress.complete("2026-12-03", 1)
        self.assertEqual((progress.status, progress.registered_date), ("completed", "2026-12-03"))

    def test_passenger_trip_status(self):  # RF-14, RF-16
        done, doing, todo = (PassengerProgress(1, i) for i in (1, 2, 3))
        done.complete("2026-12-03", 1)
        doing.start("2026-12-04", 1)
        self.assertEqual(Passenger.trip_status([todo, todo]), "pending")
        self.assertEqual(Passenger.trip_status([done, doing, todo]), "traveling")
        done2 = PassengerProgress(1, 9)
        done2.complete("2026-12-05", 1)
        self.assertEqual(Passenger.trip_status([done, done2]), "finished")


if __name__ == "__main__":
    unittest.main()

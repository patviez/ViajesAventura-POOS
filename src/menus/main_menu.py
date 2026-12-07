from menus.common import run_safely
from menus.destination_menu import manage_destinations
from menus.package_menu import check_availability, manage_packages
from menus.reservation_menu import (cancel_reservation, list_reservations, make_reservation,
                                    passengers_report, register_progress, show_history,
                                    show_progress)

ADMIN_OPTIONS = {
    "1": ("Gestionar destinos", manage_destinations),
    "2": ("Gestionar paquetes y salidas", manage_packages),
    "3": ("Consultar disponibilidad", check_availability),
    "4": ("Consultar reservas", list_reservations),
    "5": ("Registrar avance de un viaje", register_progress),
    "6": ("Consultar avance de un viaje", show_progress),
    "7": ("Pasajeros por paquete, período y estado", passengers_report),
}

CLIENT_OPTIONS = {
    "1": ("Consultar disponibilidad", check_availability),
    "2": ("Reservar un paquete", make_reservation),
    "3": ("Ver mi historial de reservas", show_history),
    "4": ("Cancelar una reserva", cancel_reservation),
}


def run_authenticated_menu(session):
    options = ADMIN_OPTIONS if session["role"] == "admin" else CLIENT_OPTIONS
    while True:
        print(f"\n***** Viajes Aventura | {session['full_name']} ({session['role']}) *****")
        for key, (label, _) in options.items():
            print(f"{key}. {label}")
        print("9. Cerrar sesión")
        choice = input("\nSeleccione una opción: ").strip()

        if choice == "9":
            print("Sesión cerrada.")
            return
        if choice in options:
            run_safely(options[choice][1], session)
        else:
            print("Opción no válida.")

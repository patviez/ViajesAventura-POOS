import os
import sys
import time
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(__file__))

from domain.read_models import STATUS_ES  # noqa: E402
from persistence.base_dao import DatabaseError  # noqa: E402
from persistence.connection import get_engine  # noqa: E402
from persistence.create_db import create_tables  # noqa: E402
from seed import seed_initial_data  # noqa: E402
from services import auth, destination_service as destinations  # noqa: E402
from services import package_service as packages  # noqa: E402
from services import progress_service as progress  # noqa: E402
from services import reservation_service as reservations  # noqa: E402

CLIENT_PASSWORD = "clave-demo-123"  # solo para esta demostración
ERRORS = (ValueError, TypeError, PermissionError, DatabaseError)


def step(title):
    print(f"\n=== {title} ===")


def expect_error(label, action):
    try:
        action()
    except ERRORS as error:
        print(f"[OK] {label}: {error}")
    else:
        print(f"[FALLO] {label}: debió rechazarse")


def login_admin():
    from dotenv import load_dotenv
    load_dotenv()
    session = auth.authenticate(os.getenv("ADMIN_EMAIL", ""), os.getenv("ADMIN_PASSWORD", ""))
    if session is None:
        raise SystemExit("No se pudo iniciar sesión como administrador. Revise ADMIN_EMAIL y ADMIN_PASSWORD en el .env.")
    return session


def show_state(admin):
    step("Reservas guardadas")
    rows = reservations.list_all_reservations(admin)
    for row in rows or []:
        print(row.describe(show_client=True))
    if not rows:
        print("(sin reservas)")
    step("Pasajeros por estado")
    _, counts = progress.passengers_report(admin)
    print(f"pendientes: {counts['pending']} | viajando: {counts['traveling']} | finalizados: {counts['finished']}")
    step("Disponibilidad")
    for offer in packages.list_offers(admin):
        print(offer)


def main():
    create_tables()
    seed_initial_data()
    admin = login_admin()
    print(f"Motor de base de datos: {get_engine()}")
    if "--check" in sys.argv:
        show_state(admin)
        return

    run = time.strftime("%H%M%S")
    start = (date.today() + timedelta(days=30)).isoformat()
    end = (date.today() + timedelta(days=37)).isoformat()

    step("1. El administrador prepara la oferta (RF-01, RF-05, RF-06, RF-17)")
    ids = [destinations.create_destination(admin, f"{name} (demo {run})", "Destino de prueba",
                                           "Actividades de prueba", cost).id
           for name, cost in (("Santiago", 120000), ("Buenos Aires", 150000), ("Mendoza", 180000))]
    package = packages.create_package(admin, f"Cono Sur {run}", ids)
    print(f"Paquete {package.id} '{package.name}' con {len(ids)} destinos. Costo total: ${package.calculate_total_cost():,.0f}")
    departure = packages.schedule_departure(admin, package.id, start, end, 3)
    print(f"Salida {departure.id}: {start} a {end}, 3 cupos, ${departure.price_per_traveler:,.0f} por viajero")

    step("2. Ana se registra, inicia sesión y reserva para 2 pasajeros (RF-09, RF-10, RF-11)")
    auth.register_client("Ana Pérez", f"ana.{run}@demo.cl", CLIENT_PASSWORD)
    auth.register_client("Pedro Soto", f"pedro.{run}@demo.cl", CLIENT_PASSWORD)
    expect_error("contraseña incorrecta", lambda: _must_fail(auth.authenticate(f"ana.{run}@demo.cl", "mala-clave-1")))
    ana = auth.authenticate(f"ana.{run}@demo.cl", CLIENT_PASSWORD)
    for offer in packages.list_offers(ana):
        print(offer)
    reservation = reservations.reserve(ana, departure.id, [("Ana Pérez", f"{run}-1"), ("Luis Pérez", f"{run}-2")])
    print(f"Reserva {reservation.id} confirmada: ${reservation.total_paid:,.0f}")

    step("3. Cupos: Pedro pide 2 (rechazo), luego 1 (ok) y luego otro más (agotada) (RF-08, RF-11)")
    pedro = auth.authenticate(f"pedro.{run}@demo.cl", CLIENT_PASSWORD)
    expect_error("2 pasajeros con 1 cupo", lambda: reservations.reserve(pedro, departure.id,
                                                                     [("Pedro Soto", f"{run}-3"), ("Rosa Soto", f"{run}-4")]))
    pedro_res = reservations.reserve(pedro, departure.id, [("Pedro Soto", f"{run}-3")])
    print(f"Reserva {pedro_res.id} confirmada. Estado de la salida: {packages.list_offers(ana)[0]}")
    expect_error("sin cupos", lambda: reservations.reserve(ana, departure.id, [("Otra Persona", f"{run}-5")]))

    step("4. Permisos (RNF-08)")
    expect_error("cliente creando paquetes", lambda: packages.create_package(ana, "Pirata", ids))
    expect_error("cliente viendo reserva ajena", lambda: reservations.get_reservation_detail(ana, pedro_res.id))
    expect_error("administrador reservando", lambda: reservations.reserve(admin, departure.id, [("X Y", f"{run}-9")]))

    step("5. El administrador registra etapas y Ana consulta su avance (RF-13, RF-14)")
    detail = reservations.get_reservation_detail(admin, reservation.id)
    first = detail.passengers[0]
    progress.register_progress(admin, reservation.id, first.passenger_id, ids[0], "completed")
    progress.register_progress(admin, reservation.id, first.passenger_id, ids[1], "in_progress")
    mine = reservations.get_reservation_detail(ana, reservation.id)
    print(mine.reservation.describe())
    for passenger in mine.passengers:
        print(f"Pasajero {passenger.full_name}: {STATUS_ES[passenger.trip_status]}")
        for stage in passenger.stages:
            print(stage)

    step("6. Historial de Ana (RF-12) y cancelación de Pedro con devolución de cupos (RF-15)")
    for row in reservations.list_my_reservations(ana):
        print(row.describe())
    reservations.cancel_reservation(pedro, pedro_res.id)
    print(f"Tras cancelar: {packages.list_offers(ana)[0]}")

    step("7. Pasajeros por paquete, período y estado (RF-16)")
    rows, counts = progress.passengers_report(admin, package.id, start, end)
    print(f"Totales -> {counts}")
    for row in progress.passengers_report(admin, package.id, status="traveling")[0]:
        print(row)

    step("Listo")
    print("Cierre el programa y ejecute 'python src/demo_flow.py --check' para comprobar que todo persiste.")


def _must_fail(session):
    if session is None:
        raise ValueError("credenciales rechazadas")


if __name__ == "__main__":
    main()

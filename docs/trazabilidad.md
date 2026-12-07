# Trazabilidad: requerimiento → modelos → código → prueba

Cada requerimiento (documento `Requerimientos Funcionales y No Funcionales.docx`) se puede seguir por todos los modelos hasta su evidencia.
Los BPMN son: **01** reserva (`03_bpmn_reserva_de_paquete`), **02** paquetes (`04_bpmn_gestion_de_paquetes`),
**03** avance (`05_bpmn_avance_del_viaje`) y **04** destinos (`07_bpmn_gestion_de_destinos`).

| RF | Caso de uso (actor) | BPMN | Clases de dominio | Tablas | Servicio / DAO | Prueba o demo |
|---|---|---|---|---|---|---|
| RF-01 Registrar destino | Registrar destino (Admin) | 04 | `Destination` | `destinations` | `destination_service.create_destination` | `test_destination_crud` · `demo_crud.py` |
| RF-02 Modificar destino | Modificar destino (Admin) | 04 | `Destination` | `destinations` | `update_destination` | `test_update_keeps_other_data_and_state` |
| RF-03 Retirar o eliminar destino | Retirar o eliminar destino (Admin) | 04 | `Destination.retire`, `active` | `destinations`, `package_destinations` | `retire_destination`, `delete_destination` | `test_destination_in_package_...` · `test_retired_destination_keeps_history` |
| RF-04 Listar destinos y su estado | Listar destinos (Admin) | 04 | `Destination` | `destinations` | `list_destinations` | `test_create_and_list_three_destinations` ? `test_retired_destination_keeps_history` |
| RF-05 Crear paquete | Crear paquete con itinerario (Admin) | 02 | `Package`, `PackageDestination` | `packages`, `package_destinations` | `package_service.create_package` · `PackageDAO.insert` | `test_package_validations` |
| RF-06 Costo total | Calcular costo total (include de RF-05 y RF-17) | 02 | `Package.calculate_total_cost` | — | `create_package`, `schedule_departure` | `test_complete_journey_and_restart` |
| RF-07 Modificar o eliminar paquete | Modificar o eliminar paquete (Admin) | 02 | `Package` | `packages`, `package_destinations`, `package_departures` | `update_package`, `delete_package` | `test_package_with_reservations_cannot_change` |
| RF-08 Disponibilidad | Consultar disponibilidad (Admin y Cliente) | 01 | `PackageDeparture.is_available` | `package_departures` | `list_offers` · `DepartureDAO.list_offers` | `test_three_slots_scenario` · `test_slots_are_independent_per_departure` |
| RF-09 Registrarse | Registrarse como cliente (Cliente) | 01 | `User` | `users` | `auth.register_client` | `test_passwords_are_stored_hashed` |
| RF-10 Iniciar sesión | Iniciar sesión (Admin y Cliente) | 01 · 02 · 03 · 04 | `User` | `users` | `auth.authenticate` | `test_login_lockout_and_neutral_failures` |
| RF-11 Reservar | Reservar paquete (Cliente) | 01 | `Reservation`, `Passenger`, `PackageDeparture.reserve_slots` | `reservations`, `passengers`, `passenger_progress`, `package_departures` | `reservation_service.reserve` · `ReservationDAO.create` | `SlotsTest` · `test_failed_reservation_rolls_back_everything` |
| RF-12 Historial | Consultar historial de reservas (Cliente) | 01 | `Reservation` | `reservations` | `list_my_reservations`, `get_reservation_detail` | `test_client_only_sees_own_reservations` |
| RF-13 Registrar avance | Actualizar etapa a en curso o completada (Admin); las etapas pendientes se crean al reservar | 03 | `PassengerProgress` | `passenger_progress` | `progress_service.register_progress` | `test_progress_rules_and_report` |
| RF-14 Consultar avance | Consultar avance de un pasajero (Admin) ? consultar solo lo propio (Cliente) | 03 | `PassengerProgress`, `Passenger.trip_status` | `passenger_progress` | `get_reservation_detail` | `test_complete_journey_and_restart` |
| RF-15 Cancelar reserva | Cancelar reserva (Cliente) | — (flujo simple, sin BPMN propio) | `Reservation.cancel`, `PackageDeparture.release_slots` | `reservations`, `package_departures` | `cancel_reservation` · `ReservationDAO.cancel` | `test_cancel_returns_slots_once` |
| RF-16 Pasajeros por paquete, periodo y estado | Consultar pasajeros de reservas confirmadas; fechas inclusivas por inicio de salida | ? | `Passenger.trip_status` | `passengers`, `passenger_progress` | `passengers_report` | `test_progress_rules_and_report` |
| RF-17 Programar salida | Programar salida del paquete (Admin) | 02 | `PackageDeparture` | `package_departures` | `schedule_departure` | `test_departure_validations` |

## Regla de ejemplo seguida por los cuatro modelos: «los cupos se descuentan por salida»

- **Requerimiento:** RF-08 y RF-11 (cupos independientes por fecha; si no alcanzan, se rechaza y no cambian).
- **BPMN 01:** decisión «¿Cupos suficientes?» → «Confirmar reserva: calcular monto y descontar cupos de la salida».
- **Clases:** `PackageDeparture.available_slots` con `reserve_slots()` / `release_slots()`; `Reservation` apunta a una salida, no al paquete.
- **BD:** `package_departures.available_slots` con `CHECK (available_slots >= 0 AND available_slots <= total_slots)`.
- **Código:** `ReservationDAO.create` descuenta con `UPDATE ... WHERE available_slots >= ?` dentro de la transacción de la reserva.
- **Prueba:** `test_three_slots_scenario` (3 cupos: 2 → confirma, 2 → rechaza y quedan 1, 1 → confirma y quedan 0).

## Requerimientos no funcionales

| RNF | Evidencia |
|---|---|
| RNF-01 hash con sal | `services/auth.py` (bcrypt) · `test_passwords_are_stored_hashed` |
| RNF-02 tres capas | `menus/` → `services/` → `persistence/`; el SQL solo está en `persistence/` |
| RNF-03 idioma | código y SQL en inglés; mensajes en español |
| RNF-04 conexión aislada | `persistence/connection.py` · `create_db.py` lee `sql/schema_<motor>.sql` |
| RNF-05 validación de entradas | `domain/` valida; `inputs.py` reintenta; `test_invalid_data_is_rejected`, `test_reservation_validations` |
| RNF-06 consultas parametrizadas y `.env` | `BaseDAO._prepare` · `.gitignore` · `test_sql_injection_attempts_do_not_alter_queries` |
| RNF-07 integridad referencial | claves foráneas, `UNIQUE` y `CHECK` en `schema_*.sql` · `test_failed_reservation_rolls_back_everything` |
| RNF-08 acceso por rol | `services/permissions.py` · `PermissionsTest` |
| RNF-09 usabilidad | `menus/common.run_safely` · pruebas de humo de menús |
| RNF-10 integridad de reservas | `BaseDAO.transaction` · `ReservationDAO.create` y `cancel` |
| RNF-11 bloqueo de login | `auth.MAX_FAILED_ATTEMPTS` · `test_login_lockout_and_neutral_failures` |
| RNF-12 rendimiento | `src/benchmark_queries.py`: 500 reservas, 30 mediciones por consulta tras calentamiento; p95 (ms): disponibilidad 0.590, historial 1.437, reporte 2.480. Python 3.14.6, SQLite 3.50.4, Windows 11; una ejecucion local reproducible |

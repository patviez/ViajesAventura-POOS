# Evaluación de seguridad de Viajes Aventura

Alcance: aplicación de consola en Python con SQLite o MySQL. Revisión del código al cierre del Sprint 3.

## Controles implementados

| Amenaza | Control | Dónde | Prueba |
|---|---|---|---|
| Robo de la base de datos | Contraseñas con hash bcrypt y sal | `services/auth.py` | `test_passwords_are_stored_hashed` |
| Fuerza bruta de contraseñas | Bloqueo de 1 minuto tras 5 intentos fallidos por correo | `auth.authenticate` | `test_login_lockout_and_neutral_failures` |
| Enumeración de cuentas | Mismo mensaje si falla el correo o la clave; se compara siempre contra un hash aunque el usuario no exista; registro duplicado con mensaje genérico | `auth.py` | misma prueba |
| Inyección SQL | Todas las consultas usan parámetros | `BaseDAO._prepare` y DAOs | `test_sql_injection_attempts_do_not_alter_queries` |
| Acceso a funciones ajenas al rol | Cada servicio verifica la sesión y el rol | `services/permissions.py` | `test_roles_are_enforced_by_services` |
| Ver o cancelar reservas de otro cliente | Filtro por usuario autenticado; la reserva ajena responde como inexistente | `reservation_service` | `test_client_only_sees_own_reservations` |
| Escalamiento de rol al registrarse | El registro público fija el rol `client`; el administrador solo se crea desde la semilla | `register_client`, `create_admin` | `PermissionsTest` |
| Sobreventa de cupos o datos a medias | Descuento con `UPDATE` condicional y transacción única | `ReservationDAO.create` | `SlotsTest`, `test_failed_reservation_rolls_back_everything` |
| Datos inconsistentes | `CHECK`, `UNIQUE` y claves foráneas en el esquema; validación en el dominio | `schema_*.sql`, `domain/` | `test_invalid_data_is_rejected`, `test_reservation_validations` |
| Secretos en el repositorio | `.env` en `.gitignore`; solo `.env.example` sin claves; `getpass` | `.gitignore`, `menus/user_menu.py` | revisión manual |

## Limitaciones conocidas y mejoras propuestas

1. **El bloqueo por intentos vive en memoria.** Se pierde al reiniciar y no se comparte entre procesos. Mejora: guardar intentos y bloqueo en una tabla.
2. **Política de contraseña mínima.** Solo exige largo. Mejora: rechazar claves comunes y exigir mezcla de caracteres.
3. **Usuario de MySQL.** El ejemplo usa `root`. Mejora: un usuario dedicado con permisos solo sobre `viajes_aventura`.
4. **Sin bitácora de auditoría.** El avance guarda la última fecha y responsable de cada etapa, no el historial de cambios. Mejora: tabla de eventos.
5. **Sesión de consola.** No caduca por inactividad. Mejora: cierre automático tras un tiempo sin uso.
6. **Documentos de pasajeros en texto.** El número de documento se guarda sin cifrar, igual que el nombre. Mejora: evaluar cifrado de la columna si el caso lo exige.
7. **La conexión a MySQL no fuerza TLS.** Aceptable en `localhost`; en red se debe activar.

Estas limitaciones son material para el criterio 4.1.5.I.20: cada una puede justificarse como aceptada para el alcance del curso o como mejora planificada.

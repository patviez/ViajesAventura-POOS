# Viajes Aventura

Sistema de consola en Python para gestionar destinos, paquetes turísticos, reservas y avance de viajes.
Proyecto TI3021 · Unidad 4 · Arquitectura en 3 capas (presentación, lógica de negocio, persistencia).

## 1. Preparar el entorno

```bash
python -m venv .venv
# Windows: .venv/Scripts/activate    |    Linux/Mac: source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env      # Windows: copy .env.example .env
```

Edite `.env` y defina `DB_ENGINE` (`sqlite` o `mysql`) y `ADMIN_PASSWORD` (mínimo 8 caracteres). Con MySQL complete también `DB_USER`, `DB_PASSWORD` y `DB_PORT`, y cree antes la base:
`CREATE DATABASE viajes_aventura CHARACTER SET utf8mb4;`
El `.env` real nunca se sube a Git.

## 2. Ejecutar

```bash
python src/main.py
```

Al iniciar se crean las tablas en SQLite y la cuenta administradora indicada en `.env`.

## 3. Pruebas automáticas

```bash
python -m unittest discover -s tests -v
python src/benchmark_queries.py
```

Usan una base SQLite temporal, así que se pueden repetir sin afectar los datos locales. El benchmark también usa una base temporal, crea 500 reservas y mide disponibilidad, historial y reporte 30 veces tras calentamiento; informa mediana, p95 y máximo.

Los archivos Python se mantienen en ASCII: los mensajes conservan el español sin tildes ni signos invertidos. El código no contiene comentarios ni docstrings. Cubren: esquema y claves foráneas, CRUD de destinos,
recorrido completo administrador + cliente, cupos (escenario 2 + 2 + 1 con 3 cupos), cancelación, permisos por rol, historial filtrado por cliente,
bloqueo de login, contraseñas como hash, inyección SQL, avance por pasajero, reporte por paquete/período/estado y persistencia tras reiniciar.

## 4. Demostración del recorrido completo (Sprint 3)

Funciona igual con cada motor; cambie `DB_ENGINE` en el `.env` y repita.

```bash
python src/demo_flow.py           # administrador prepara oferta, Ana reserva, cupos, permisos, avance, cancelación y reporte
python src/demo_flow.py --check   # en una terminal nueva: comprueba que reservas y avance persisten tras reiniciar
python src/demo_crud.py           # CRUD de Destinos con tres destinos ficticios
python src/main.py                # menú interactivo (administrador con el correo del .env; clientes se registran solos)
```

## Estructura

| Carpeta | Capa | Contenido |
|---|---|---|
| `src/menus/` | Presentación | Menús de consola; los errores se muestran y el menú continúa |
| `src/services/` | Lógica de negocio | Autenticación, permisos y reglas: destinos, paquetes y salidas, reservas, avance y reportes |
| `src/domain/` | Dominio | Entidades con sus validaciones (`Destination`, `Package`, `PackageDeparture`, `Reservation`, `Passenger`, `PassengerProgress`) y modelos de lectura |
| `src/persistence/` | Persistencia | Conexión, DAOs con SQL parametrizado, transacciones y `sql/schema_sqlite.sql` / `schema_mysql.sql` |
| `tests/` | Pruebas | `unittest`, sin dependencias extra |
| `docs/` | Documentación | Requerimientos, modelos, trazabilidad, evaluación de seguridad, registro de IA |

## Estado de requerimientos

| Requerimiento | Estado |
|---|---|
| RF-01 a RF-04 (destinos; retiro en RF-03) | Implementado y probado |
| RF-05, RF-06, RF-07, RF-17 (paquetes, costo, salidas) | Implementado y probado |
| RF-08 (disponibilidad por salida) | Implementado y probado |
| RF-09, RF-10 (registro y login seguro) | Implementado y probado |
| RF-11, RF-12, RF-15 (reservas con pasajeros, historial, cancelación) | Implementado y probado |
| RF-13, RF-14, RF-16 (avance por pasajero, consulta y reporte) | Implementado y probado |

## Documentos de diseño (`docs/`)

`01_modelo_fisico_v2`, `02_casos_de_uso`, `03` a `05` y `07` (BPMN: reserva, paquetes, avance y destinos), `06_clases_uml`,
`trazabilidad.md` (RF → caso de uso → BPMN → clases → tablas → código → prueba), `evaluacion_seguridad.md`,
`registro_ia.md` y `matriz_rubrica.md`.

## Convenciones

Código Python y SQL en inglés; mensajes al usuario en español. Toda integración a `main` pasa por un Pull Request aprobado por el compañero.

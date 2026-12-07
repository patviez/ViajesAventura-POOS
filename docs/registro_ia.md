# Registro de uso de IA

Regla del curso: **sugerencia → decisión → comprobación → resultado**. La IA propone; el equipo ejecuta, compara con el caso y justifica.
Cada integrante debe poder explicar cada fila y agregar las suyas. Las filas 1 a 5 se generaron al revisar el proyecto con un asistente de IA;
**antes de entregarlas, verifíquenlas ustedes** (ejecuten la comprobación) y completen «Responsable».

| N.º | Fecha | Sugerencia de la IA | Decisión y justificación | Comprobación realizada | Resultado | Responsable |
|---|---|---|---|---|---|---|
| 1 | 2026-12 | `src/persistence/base_dao.py` no compilaba: `DatabaseError` y `_convert` no tenían cuerpo | **Aceptada.** Un error de sintaxis impide arrancar todo el proyecto | `python -m compileall src` y `unittest discover` | Compila y pasan las pruebas | |
| 2 | 2026-12 | `Package` guardaba fechas y cupos: no permite cupos independientes por fecha (pregunta de validación de la semana 2) | **Aceptada.** Se separó `PackageDeparture` (salida) del paquete (itinerario) | `test_slots_are_independent_per_departure` | Dos salidas del mismo paquete tienen cupos propios | |
| 3 | 2026-12 | Descontar cupos con `UPDATE ... WHERE available_slots >= ?` en una transacción, en vez de leer y luego escribir | **Aceptada.** Evita que dos solicitudes simultáneas sobrevendan la salida | `test_three_slots_scenario`, `test_failed_reservation_rolls_back_everything` | Con 3 cupos: 2 confirma, 2 rechaza (quedan 1), 1 confirma | |
| 4 | 2026-12 | MySQL devuelve `date` y `Decimal`, no texto y float como SQLite; el dominio fallaría | **Aceptada.** Se normaliza en `persistence/convert.py` | Pruebas con SQLite. **Pendiente: ejecutar `demo_flow.py` con MySQL real** | Verificar con MySQL | |
| 5 | 2026-12 | Comparar siempre contra un hash en el login y bloquear tras 5 fallos | **Aceptada con límite:** el bloqueo queda en memoria (ver `evaluacion_seguridad.md`) | `test_login_lockout_and_neutral_failures` | Bloqueo y mensajes neutros comprobados | |
| 6 | | *(agreguen aquí una sugerencia que **descartaron** y por qué)* | | | | |

## Plantilla para nuevas entradas

- **Prompt (resumen):** qué regla o fragmento se entregó a la IA.
- **Sugerencia:** caso límite o fallo propuesto, con el resultado esperado.
- **Contraste con el requerimiento:** qué RF o RNF lo respalda o lo contradice.
- **Comprobación:** datos ficticios usados y comando ejecutado.
- **Decisión:** aceptar, adaptar o descartar, con su justificación.

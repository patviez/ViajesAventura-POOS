# Matriz de la rúbrica ES4 → evidencia del proyecto

Los criterios **G** son grupales (50 %) y los **I** se evalúan en la defensa individual (50 %). Esta matriz muestra qué evidencia existe y qué debe
completar o poder explicar el equipo. No asigna niveles: eso lo decide el docente.

| Criterio | Pts | Evidencia en el repositorio | Falta o conviene reforzar |
|---|---|---|---|
| **4.1.1.G.1** Identifica RF y RNF | 3 | `Requerimientos Funcionales y No Funcionales.docx`: RF-01 a RF-17 y RNF-01 a RNF-12 (seguridad, arquitectura, integridad, usabilidad y rendimiento) | Revisar que el informe (sección 1) explique el alcance y qué RNF cubre cada riesgo |
| **4.1.1.G.2** Clasifica y prioriza | 3 | Columna de prioridad (Alta/Media) en cada requerimiento | Escribir en el informe el **criterio** de priorización (p. ej. «Alta = bloquea el recorrido de reserva o protege datos») y las dependencias (RF-10 antes que el resto) |
| **4.1.1.G.3** Redacta con estructura | 4 | Cada requerimiento tiene identificador, enunciado, prioridad y criterio de aceptación comprobable | Evitar términos vagos al editar; cada criterio debe poder ejecutarse (ver `trazabilidad.md`) |
| **4.1.1.I.4** Requerimientos responden a la problemática | 10 | `trazabilidad.md`: cada RF llega a un caso de uso, BPMN, clases, tablas, código y prueba | Cada integrante debe poder explicar, con el caso de Viajes Aventura, por qué un RF existe y qué necesidad de la agencia resuelve |
| **4.1.2.G.5** BPMN | 3 | Cuatro BPMN en `docs/`: reserva, paquetes, avance y destinos (`03`, `04`, `05`, `07`), con responsables y decisiones | Abrir `07_bpmn_gestion_de_destinos.drawio` en draw.io: se derivó del BPMN de paquetes y puede necesitar ajustar el tamaño de algún texto. RF-15 no tiene BPMN propio (decisión documentada) |
| **4.1.2.G.6** Casos de uso | 3 | `02_casos_de_uso` con límite del sistema, dos actores y 17 RF; Cliente ve solo lo propio | — |
| **4.1.2.G.7** Clases UML | 4 | `06_clases_uml`: atributos, métodos, multiplicidades, clase de asociación; coincide con `src/domain/` | Si cambian el código, actualicen el diagrama (el encabezado afirma que coincide) |
| **4.1.2.I.8** Coherencia y trazabilidad | 10 | `trazabilidad.md` y la regla «cupos por salida» seguida en BPMN, clases, BD, código y prueba | Prepararse para recorrer **una regla** por todos los modelos frente al docente |
| **4.1.3.G.9** Roles del equipo | 3 | — | **No está en el repo**: definir y justificar roles en el informe y en Jira |
| **4.1.3.G.10** Product Backlog | 3 | — | **Jira**: backlog priorizado con UML, BPMN, funcionalidades pendientes e informe final |
| **4.1.3.G.11** Sprint Backlog | 3 | — | **Jira**: tarjetas de cada sprint con responsable, revisor y evidencia enlazada |
| **4.1.3.I.12** Tiempos y entregables | 3 | Entregas por semana según las slides | Registrar fechas reales en Jira; justificar cualquier atraso |
| **4.1.4.G.13** Implementa respetando UML y POO | 4 | Entidades con encapsulamiento y validación (`domain/`), clases de servicio y DAO con herencia (`BaseDAO`), abstracción (`_convert`) | Poder explicar dónde hay herencia (`BaseDAO` → DAOs), abstracción y encapsulamiento; el polimorfismo es el uso de `_convert` por DAO |
| **4.1.4.G.14** Persistencia de destinos, paquetes y reservas | 4 | SQLite y MySQL; `test_data_persists_after_restart`, `demo_flow.py --check` | **Probar con MySQL real** (no se pudo ejecutar en el entorno de desarrollo de esta guía) y guardar la salida como evidencia |
| **4.1.4.G.15** CRUD | 4 | CRUD de destinos y de paquetes; validaciones, confirmaciones, errores controlados | — |
| **4.1.4.I.16** Uso crítico de IA | 10 | `registro_ia.md` con plantilla y sugerencias reales ya revisadas | Cada integrante debe **ejecutar, comprender y justificar** las suyas; agregar sus propias entradas |
| **4.1.5.G.17** Autenticación con librerías oficiales | 4 | `bcrypt` (librería oficial) con sal; `getpass` para no mostrar la clave | — |
| **4.1.5.G.18** Valida credenciales | 4 | Correo y clave validados, mensaje neutro, bloqueo tras 5 fallos, comparación en tiempo constante, tope de 72 bytes de bcrypt; `test_login_lockout_and_neutral_failures` | — |
| **4.1.5.I.19** Protege información sensible | 8 | Contraseñas como hash, `.env` fuera de Git, consultas parametrizadas, cliente solo ve lo propio | Ver `evaluacion_seguridad.md` para explicar límites conocidos |
| **4.1.5.I.20** Evalúa y optimiza la seguridad con IA | 10 | `evaluacion_seguridad.md`: amenazas, controles, pruebas y mejoras pendientes | Repetir la revisión con su propia herramienta de IA, registrarla en `registro_ia.md` y justificar qué se aceptó |

## Antes de la defensa

1. Ejecutar `python -m unittest discover -s tests -v` y `python src/demo_flow.py` con **cada** motor; guardar las salidas.
2. Tener los PR aprobados por el compañero y enlazados en Jira (la rúbrica evalúa aportes individuales).
3. Entregar el informe técnico con las seis secciones de la guía; reutilizar `trazabilidad.md`, `evaluacion_seguridad.md` y `registro_ia.md`.

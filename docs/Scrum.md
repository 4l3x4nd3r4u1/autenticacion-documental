# Scrum unificado · v2.0

Objetivo de producto: permitir registrar, consultar y comparar fotografías autorizadas de documentos, con evidencia reproducible de compatibilidad visual y geométrica. No sustituir la validación oficial del emisor. El plazo original fue de 2 semanas; esta planificación organiza 2 sprints de 7 días, no afirma que se hayan ejecutado ceremonias sin evidencia.

## Product Backlog e historias

| HU | Historia del operador | Valor | Prioridad | Criterios esenciales | Estado |
|---|---|---|---|---|---|
| HU01 | Como operador quiero registrar una fotografía para conservarla y analizarla después. | Evidencia disponible | Alta | Aceptar JPG/JPEG/PNG válidos; límites; ID único; metadatos, almacenamiento y estado Pendiente; consentimiento visible. | Backend probado; interfaz por validar en WSL |
| HU02 | Como operador quiero consultar y seleccionar las fotografías registradas para localizar evidencia sin volver a cargarla. | Recuperación | Alta | Galería; abrir sin analizar; datos sobreviven a reinicio; separar consulta/análisis. | Backend probado; interfaz por validar |
| HU03 | Como operador quiero analizar una fotografía con una referencia para obtener una explicación de compatibilidad. | Resultado reproducible | Alta | Catálogo; detección automática con alternativa manual; homografía; registro robusto; 3.1–3.11; score, clasificación, razones, mapa de calor y matrices; no emitir score cuando falte evidencia. | Prototipo probado sintéticamente, falta validación física y pasaporte |
| HU04 | Como operador quiero consultar análisis previos y descargar sus reportes para documentar revisiones. | Trazabilidad | Alta | Historial con fecha, referencia, score y estado; reabrir; JSON con métricas, transformaciones, imágenes y razones. | Backend probado; interfaz por validar |

### Criterios INVEST

Las cuatro historias representan resultados verificables para el operador, pueden negociarse y desglosarse, aportan valor, son estimables mediante sus tareas y se comprueban con criterios observables. La dependencia natural HU01→HU02→HU03→HU04 no impide desarrollar módulos en paralelo, aunque reduce su independencia de entrega. Los 11 requisitos matemáticos se mantienen como criterios y tareas de HU03, no como historias separadas. La selección de referencias es parte de HU03. Se conservan los objetivos de ambos planes originales.

## Sprint Backlog propuesto

| Sprint | Meta | Actividades | Evidencia |
|---|---|---|---|
| 1 (días 1–7) | Registro, consulta y análisis inicial | HU01/HU02; catálogo; 3.1–3.6; UI y almacenamiento; prueba básica | Carga, galería, homografía y registro demostrados |
| 2 (días 8–14) | Evidencia matemática, reportes y validación | HU03/HU04; 3.7–3.11; clasificación y máscaras; historial y JSON; pruebas de captura y entrega | Demo 30°, pruebas, trazabilidad, informe y limitaciones |

## Trabajo pendiente prioritario

- HU03: validación física de fotografías impresas; BUG-001 permanece abierto hasta repetir pruebas reales.
- HU03: referencia autorizada del pasaporte boliviano y validación independiente. Cédula: ampliar pruebas con muestras autorizadas de titulares distintos; no tratar la autocomparación como validación del algoritmo.
- HU03: 3.4 patrones reales, 3.7 cámara calibrada, 3.8 validación angular física, 3.9 curvatura física, 3.10 DPI físico, 3.11 patrones observados reales y visibilidad.
- HU01/HU02/HU04: confirmar compilación React y recorrido completo en Ubuntu/WSL; revisar privacidad, almacenamiento y exportación.

## Responsabilidades y ceremonias

Propuesta, a confirmar entre los dos integrantes: un integrante valida geometría, fotografías y calibración; el otro valida persistencia, interfaz, referencia e informe. Ambos revisan el código y pruebas cruzadas. Definir conjuntamente Product Owner y Scrum Master; no se atribuyen cargos sin acuerdo. Sprint Planning al inicio, Daily de 15 minutos (bloqueos y siguientes tareas), Review con demo y Retrospectiva al cierre. No se registra una ceremonia como realizada sin evidencia.

## Definition of Ready y Done

Ready: HU entendida, criterios observables, referencia de prueba autorizada si corresponde, dependencias y límites conocidos. Done: código integrado y legible, pruebas automatizadas y manuales correspondientes, sin regresiones, evidencia reproducible, documentación actualizada, limitaciones explícitas y aceptación de ambos integrantes. Un requisito implementado pero no comprobado en WSL o con muestras reales sigue pendiente de aceptación final.

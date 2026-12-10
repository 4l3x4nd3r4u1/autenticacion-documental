**Versión integrada 2.0 **

## 1. Iniciativa

Desarrollar un sistema web que permita registrar fotografías de documentos de identidad, compararlas automáticamente con una referencia documental y presentar evidencia visual y matemática para apoyar una decisión de revisión.

El sistema no certifica autenticidad legal. Su resultado expresa compatibilidad visual y geométrica experimental con una referencia determinada.

## 2. Problema

### 2.1 Situación problemática

La revisión de documentos fotografiados suele realizarse de manera manual. La persona encargada debe observar la imagen, corregir mentalmente la inclinación, comparar elementos gráficos y decidir si existen diferencias. Este proceso es lento, depende de la experiencia del operador y no siempre deja evidencia reproducible.

### 2.2 Causas

- Fotografías tomadas con diferentes ángulos, distancias e iluminación.
- Comparación manual de patrones y elementos gráficos.
- Ausencia de una referencia digital versionada para cada documento.
- Dificultad para distinguir una alteración de una diferencia causada por la captura.
- Falta de métricas y trazabilidad para justificar la decisión.

### 2.3 Problema central

La verificación preliminar de documentos fotografiados es lenta, subjetiva y difícil de justificar mediante evidencia cuantificable.

### 2.4 Consecuencias

- Filas y tiempos de espera más prolongados.
- Posibilidad de aceptar documentos incompatibles.
- Posibilidad de rechazar documentos válidos por una mala captura.
- Falta de evidencia visual y matemática para revisar una decisión.
- Dificultad para repetir el análisis bajo las mismas condiciones.

### 2.5 Formulación del problema

¿Cómo apoyar la verificación preliminar de una fotografía de documento de identidad mediante corrección geométrica, comparación matricial y visualización de diferencias, de modo que el operador obtenga un resultado explicable y reproducible?

## 3. Objetivo

### 3.1 Objetivo general

Implementar un prototipo web que analice automáticamente una fotografía de documento frente a una referencia y genere un resultado experimental acompañado de evidencia visual y matemática.

### 3.2 Objetivos específicos

- Registrar fotografías documentales para analizarlas posteriormente.
- Consultar y seleccionar fotografías registradas.
- Detectar automáticamente el documento y corregir su perspectiva.
- Alinear la fotografía con una referencia documental.
- Comparar regiones fijas mediante gradientes, correlación y SVD.
- Verificar la visibilidad y cobertura de regiones geométricas.
- Generar score, clasificación, razones y mapa de calor.
- Mostrar las transformaciones utilizadas en la interfaz.
- Mantener una trazabilidad básica de cada análisis.

## 4. Alcance

### Incluido en el MVP

- Fotografías JPG, JPEG y PNG.
- Registro local de fotografías.
- Consulta visual de fotografías registradas.
- Muestra sintética calibrada a 30° y anverso didáctico de cédula boliviana; catálogo del pasaporte corriente boliviano, pendiente de referencia autorizada.
- Corrección de perspectiva mediante homografía.
- Orientación automática mediante candidatos de registro; selección manual de cuatro esquinas como respaldo.
- Alineación afín cuando existen coincidencias suficientes.
- Gradientes, correlación y comparación SVD.
- Verificación de regiones fijas.
- Score experimental y estado `Compatible`, `No concluyente` o `Posiblemente diferente`.
- Mapa de calor e imágenes de evidencia.

### Fuera del alcance actual

- Certificación legal de autenticidad.
- Verificación física de hologramas o tinta.
- Lectura confiable de datos personales mediante OCR.
- Canal infrarrojo real.
- Corrección de lente sin calibración de cámara.
- Corrección avanzada de curvatura de documentos reales: objetivo pendiente de validación, no excluido del requisito docente.
- Gestión multiusuario y despliegue productivo.
- Certificación de formatos oficiales y calibración de umbrales sobre documentos de diferentes titulares, pendientes de muestras autorizadas.

El MVP incluye historial persistente y reporte JSON completo; ambos deben comprobarse también desde el navegador.

## 5. Factibilidad

### 5.1 Factibilidad técnica

El prototipo utiliza herramientas de código abierto:

| Componente | Tecnología | Uso |
|---|---|---|
| Interfaz | React y Vite | Carga, consulta y visualización |
| API | Python y FastAPI | Recepción y coordinación del análisis |
| Procesamiento | NumPy y OpenCV | Matrices, geometría e imágenes |
| Pruebas | Pytest | Pruebas unitarias y de integración |
| Persistencia MVP | Archivos locales y JSON | Fotografías, metadatos y resultados |

Las rutas del proyecto utilizan `pathlib`, por lo que el código es portable entre Linux, macOS y Windows. Cada equipo debe instalar sus propias dependencias; no se debe compartir el entorno virtual.

### 5.2 Factibilidad operativa

El sistema está dirigido a una persona encargada de revisar documentos. El flujo se mantiene reducido:

1. Registrar una fotografía.
2. Consultar las fotografías.
3. Seleccionar una fotografía para analizarla.
4. Revisar score, razones, imágenes y métricas.

No requiere capacitación técnica para el flujo principal. Las operaciones matemáticas se ejecutan internamente.

### 5.3 Factibilidad económica

El MVP no requiere licencias comerciales ni servicios externos de pago. Puede ejecutarse en una computadora con cámara o con fotografías previamente capturadas. Los costos principales corresponden al equipo disponible, almacenamiento y eventual obtención autorizada de una referencia documental.

### 5.4 Factibilidad legal y de privacidad

- No se deben subir documentos personales al repositorio.
- Las fotografías se almacenan localmente en `data/uploads/`.
- Los resultados se almacenan localmente en `data/analysis/`.
- La referencia utilizada actualmente es didáctica y tiene campos variables cubiertos.
- Una referencia oficial debe contar con autorización de uso.
- El resultado del prototipo no reemplaza la validación del emisor.

## 6. Marco teórico

### 6.1 Representación matricial

Una imagen RGB se representa como un arreglo tridimensional de dimensiones alto × ancho × 3. Cada píxel contiene valores de color que pueden analizarse mediante operaciones matriciales.

### 6.2 Coordenadas homogéneas y homografía

Una homografía es una matriz 3 × 3 que relaciona cuatro esquinas observadas en una fotografía con las esquinas de una vista rectangular. Permite corregir la perspectiva de un documento fotografiado en ángulo.

### 6.3 Transformación afín

Una transformación afín 2 × 3 permite corregir desplazamiento, escala, rotación y deformaciones lineales residuales después de la corrección proyectiva.

### 6.4 Gradientes

Los gradientes Sobel miden cambios de intensidad en las direcciones horizontal y vertical. En el proyecto se utilizan como indicador de bordes y textura.

### 6.5 Correlación y SVD

La correlación estima qué tan relacionadas están las intensidades de dos imágenes. La descomposición en valores singulares resume parte de la estructura matricial de una región y permite compararla con la referencia.

### 6.6 Verificación geométrica

Las regiones fijas se modelan como polígonos. Se verifica si están dentro de la imagen, si fueron recortadas y si mantienen cobertura visible.

### 6.7 Orientación 3D

La pose se estima mediante `solvePnP` con parámetros intrínsecos aportados, y se expresa mediante un ángulo y un cuaternio XYZW. Sin calibración no se reporta una pose. Se calcula la visibilidad planar de las regiones dentro del frustum de cámara. La prueba sintética tiene una pose conocida; la validación física permanece pendiente.

### 6.8 Proyecciones y deformaciones

La corrección radial se realiza con parámetros de lente calibrados. El flujo óptico estima desplazamientos locales limitados; solo se aplica si reduce el error, y las métricas forenses conservan la imagen alineada sin deformación. El registro local de textura mediante ECC proporciona una matriz y una descomposición de rotación y escala.

### 6.9 Window-Viewport y análisis de seguridad

Una matriz de escalado y traslación transforma coordenadas canónicas al viewport unitario; Canvas incorpora la densidad de píxeles de la pantalla. El DPI físico de una foto casual no se infiere de su resolución. El análisis de correlación intercanal y bloques JPEG complementa la comparación, sin probar por sí solo manipulación. Las intersecciones de líneas observadas se validan en la muestra ficticia, no en hologramas físicos.

## 7. Marco práctico

El pipeline implementado es:

```text
Fotografía registrada
        ↓
Detección automática del documento
        ↓
Ordenamiento de esquinas y homografía
        ↓
Vista corregida
        ↓
Registro afín con ORB/SIFT, normalización y RANSAC
        ↓
Gradientes + correlación + SVD + intercanal/JPEG
        ↓
Verificación de regiones fijas
        ↓
Score + razones + mapa de calor + reporte persistente
```

Si la alineación afín no es confiable, el sistema la rechaza y devuelve `No concluyente` en lugar de mostrar una transformación inválida.

## 8. Épica y requisitos funcionales

### Épica 1 — Gestionar y analizar fotografías documentales

El operador necesita registrar fotografías, consultarlas y analizar una selección frente a una referencia documental para obtener evidencia de compatibilidad.

| Requisito | Descripción | HU | Estado |
|---|---|---|---|
| RF01 | Registrar una fotografía documental | HU01 | Implementado |
| RF02 | Consultar y seleccionar fotografías registradas | HU02 | Implementado |
| RF03 | Analizar una fotografía y explicar el resultado | HU03 | Prototipo probado sintéticamente |
| RF04 | Consultar análisis anteriores y descargar reportes | HU04 | API probada, interfaz pendiente de validación |

## 9. Historias de usuario

### HU01 — Registrar una fotografía documental para analizarla posteriormente

**Como** encargado de verificar documentos, **quiero** registrar una fotografía documental **para** conservarla y analizarla después.

**Criterios de aceptación:**

- Aceptar JPG, JPEG y PNG.
- Validar que el archivo sea una imagen legible.
- Validar tamaño y resolución mínima.
- Asignar un identificador único.
- Guardar la fotografía y sus metadatos.
- Registrar el estado inicial `Pendiente`.
- Mostrar consentimiento de uso y guardar datos localmente; limitar el tamaño a 10 MB y 24 MP, con mínimo de 200 px por lado.

**Valor:** conserva una evidencia disponible para revisión posterior.

### HU02 — Consultar las fotografías documentales registradas

**Como** encargado de verificar documentos, **quiero** consultar las fotografías registradas **para** identificar cuál deseo visualizar o analizar.

**Criterios de aceptación:**

- Mostrar las fotografías en una cuadrícula.
- Permitir abrir una fotografía sin iniciar un análisis.
- Mantener las imágenes disponibles después de recargar la página.
- Separar el flujo de visualización del flujo de análisis.

**Valor:** permite localizar una evidencia sin volver a cargarla.

### HU03 — Analizar una fotografía seleccionada y explicar su compatibilidad

**Como** encargado de verificar documentos, **quiero** analizar una fotografía seleccionada **para** conocer su compatibilidad con una referencia y entender las razones del resultado.

**Criterios de aceptación:**

- Mostrar una acción separada llamada `Analizar imagen`.
- Mostrar la lista de fotografías para seleccionar una.
- Detectar automáticamente el documento y sus esquinas.
- Corregir la perspectiva y la orientación.
- Intentar la alineación afín con coincidencias confiables.
- Calcular score, gradientes, correlación y SVD.
- Verificar regiones fijas y cobertura.
- Mostrar `Compatible`, `No concluyente` o `Posiblemente diferente`.
- Mostrar razones, vista corregida, vista alineada, mapa de calor y matrices.
- Detección automática por defecto; permitir marcar cuatro esquinas cuando falle (ajuste respecto del informe original).
- Seleccionar una referencia versionada, comparar zonas fijas y mantener evidencia de los 11 puntos matemáticos del docente.
- No emitir score cuando falte evidencia; distinguir resultado experimental de autenticidad legal.

**Valor:** entrega el resultado principal y evidencia para revisarlo.

### HU04 — Consultar los análisis realizados y descargar sus reportes

**Como** encargado de verificar documentos, **quiero** consultar análisis anteriores y descargar sus reportes **para** documentar las revisiones realizadas.

**Criterios de aceptación:**

- Mostrar los análisis realizados junto con fecha, score y estado.
- Permitir abrir nuevamente el resultado.
- Descargar un reporte JSON con imágenes codificadas en base64 (HTML opcional).
- Incluir imágenes, métricas, razones y transformaciones.

**Valor:** permite conservar y compartir evidencia del análisis.

## 10. Criterios INVEST

Las HUs están formuladas alrededor de resultados de usuario y no de tareas internas. Registrar una fotografía aporta conservar evidencia; consultarla aporta localizarla; analizarla aporta la decisión explicada; y descargar el reporte aporta trazabilidad.

Las fases matemáticas, endpoints y funciones de OpenCV son tareas internas para cumplir HU03. No se presentan como HUs separadas porque calcular una homografía o generar un mapa de calor no constituye por sí solo una necesidad completa del operador.

## 11. Product backlog

| Prioridad | Elemento | Estado de integración |
|---|---|---|
| Alta | HU01: registro | API comprobada; UI pendiente de validación en WSL |
| Alta | HU02: consulta | API comprobada; UI pendiente de validación en WSL |
| Alta | HU03: análisis y catálogo | Prototipo probado en muestras sintéticas y autocomparación de cédula |
| Alta | HU04: historial y JSON | API comprobada; UI pendiente de validación en WSL |
| Alta | BUG-001: fotografías físicas | Abierto, se mejoró registro y diagnóstico |
| Alta | Pasaporte boliviano | Falta referencia autorizada y validación |
| Alta | Requisitos 3.4, 3.7–3.11 | Implementaciones iniciales; falta validación física |
| Alta | Calibrar score y umbrales | Pendiente con muestras independientes |

## 12. Plan de sprints

Plan unificado de dos semanas. No se atribuyen ceremonias ni tiempos reales sin registros.

### 12.1 Sprint 1 — Registro, consulta y análisis inicial (días 1–7)

- Preparar FastAPI, React, catálogo y persistencia local.
- HU01, HU02 y tareas 3.1–3.6 de HU03.
- Verificar carga, almacenamiento, listado, visualización y homografía.

### 12.2 Sprint 2 — Análisis, trazabilidad y validación (días 8–14)

- HU03, tareas 3.7–3.11; máscaras, clasificación y diagnóstico.
- HU04: historial y reporte descargable.
- Pruebas de captura, referencia autorizada de pasaporte, revisión del informe y defensa.

### 12.3 Sprint Review y retrospectiva

Demostrar registro → consulta → análisis → evidencia → historial → descarga. Revisar problemas de captura, calibración, falsas conclusiones y alcance pendiente. Los roles y responsables se acuerdan entre integrantes. Se propone una Daily de 15 minutos y Review y Retrospectiva al finalizar cada sprint.

## 13. Vistas del sistema

### 13.1 Vista funcional

```text
Operador
  ├── Registrar fotografía
  ├── Ver imágenes
  ├── Analizar imagen
  │     ├── Corregir perspectiva
  │     ├── Comparar con referencia
  │     └── Mostrar resultado y evidencia
  └── Consultar historial y descargar JSON
```

### 13.2 Vista estática

```text
React/Vite
    ↓ HTTP
FastAPI
    ├── Registro y consulta de fotografías
    ├── Coordinación del análisis
    └── Consulta de evidencias y reportes JSON
          ↓
NumPy/OpenCV
    ├── Geometría
    ├── Registro
    ├── Métricas
    └── Mapa de calor
          ↓
Almacenamiento local
    ├── data/uploads/
    ├── data/metadata/
    └── data/analysis/
```

### 13.3 Vista dinámica

```text
1. El operador pulsa «Analizar imagen».
2. React consulta GET /api/images.
3. El operador selecciona una fotografía.
4. React envía POST /api/images/{id}/analyze.
5. FastAPI carga la fotografía y la referencia.
6. OpenCV corrige, alinea y compara.
7. FastAPI guarda las evidencias y devuelve JSON.
8. React muestra score, razones, imágenes y matrices.
```

## 14. Pruebas automatizadas y enfoque TDD

La suite unificada conserva las 10 pruebas de regresión de v1.2 e incorpora 15 casos adicionales, incluyendo los casos parametrizados. Se verificaron geometría, cuaternios, gradientes, referencia sintética a 30°, registro ante ruido simulado, rechazo de archivos, persistencia, catálogo, autocomparación de cédula, máscaras, historial, reporte JSON, frustum planar, registro local y deformación controlada.

Resultado real ejecutado en el entorno Linux de integración: **25 passed** (Python 3.13.5, FastAPI 0.128.2, OpenCV 4.13). La prueba sintética produjo aproximadamente 93.92% de compatibilidad, 30° de inclinación y 0.620 px de error de registro. La autocomparación de la referencia de cédula obtuvo 100%: comprueba el flujo, no la capacidad de distinguir documentos falsos. Las pruebas de ruido y deformación son sintéticas, no validan fotografías físicas. La sintaxis JSX pasó la verificación; la compilación Vite y la prueba visual en WSL aún no se ejecutaron porque el entorno no pudo acceder al registro npm.

Se recomienda el ciclo TDD (prueba que falla, implementación y refactorización) para los pendientes; no se afirma que exista evidencia de todo el proceso TDD histórico.

## 15. Escenarios BDD

### Registrar una fotografía

```text
Dado que el operador tiene una fotografía JPG válida
Cuando la selecciona desde la interfaz
Entonces el sistema la guarda y la muestra en la galería
```

### Consultar fotografías

```text
Dado que existen fotografías registradas
Cuando el operador pulsa «Ver imágenes»
Entonces el sistema muestra la galería sin iniciar análisis
```

### Analizar una fotografía

```text
Dado que existe una fotografía y una referencia documental
Cuando el operador pulsa «Analizar imagen» y selecciona una fotografía
Entonces el sistema corrige la perspectiva, calcula métricas y muestra el resultado
```

### Obtener un resultado no concluyente

```text
Dado que la fotografía tiene reflejos o pocas coincidencias
Cuando se ejecuta el análisis
Entonces el sistema muestra «No concluyente» y explica las causas
```

### Consultar historial y descargar evidencia

Dado que hay un análisis guardado, cuando el operador lo selecciona y descarga el reporte, entonces se recuperan los mismos resultados, matrices, motivos e imágenes aun después de reiniciar el servidor.

## 16. Definition of Done

Una HU se considera terminada cuando:

- su comportamiento está implementado;
- sus criterios de aceptación se pueden demostrar;
- tiene pruebas correspondientes;
- no introduce regresiones;
- está integrada en la versión compartida con trazabilidad de cambios (commit claro si se usa Git);
- sus limitaciones están documentadas.

## 17. Estado actual y limitaciones

La versión conjunta utiliza FastAPI y React/Canvas del primer integrante, adaptando el almacenamiento, galería, metadatos, referencia didáctica y enfoque de regiones fijas del segundo. Se incorporó historial y JSON, y se amplió la evidencia matemática. El sistema es portable a Linux y WSL; los entornos virtuales se crean localmente. No se realizó push ni merge en GitHub.

La referencia de cédula fue aportada por el compañero y declara procedencia institucional del SEGIP. Se cubrió adicionalmente un fragmento de fecha y se excluyó la zona correspondiente. No es una referencia certificada. El pasaporte, central en el desafío docente, está pendiente de una muestra autorizada y no emite score hasta definir y validar las regiones. Se conserva la muestra ficticia de 30° para reproducir el desafío matemático.

### 17.1 Matriz de trazabilidad de los requisitos del docente

| Punto | Implementación v2.0 | Pendiente para cumplimiento completo |
|---|---|---|
| 3.1 Álgebra lineal e imágenes | Tensor RGB | IR es opcional; requeriría sensor y captura compatibles |
| 3.2 Sistemas de coordenadas | Esquinas y normalización canónica | Robustez en capturas recortadas |
| 3.3 Vectores | Sobel y comparación de gradientes | Microtexturas reales, resolución y ruido |
| 3.4 Transformaciones lineales | Descomposición del afín y registro local ECC en patrón sintético | Validar patrones reales autorizados |
| 3.5 Coordenadas homogéneas | Homografía 3×3, prueba sintética a 30° | Pasaporte real autorizado |
| 3.6 Transformaciones afines | ORB/SIFT, RANSAC y rechazo de registros débiles | Prueba con fotografías físicas de distintos tipos |
| 3.7 Proyecciones | Corrección con intrínsecos y distorsión; CLI de calibración | Calibración física y validación de lente |
| 3.8 Orientación 3D | solvePnP y cuaternio con calibración | Validación física |
| 3.9 Generalización | Flujo óptico, corrección si mejora el error; prueba sintética | Curvatura real; compensación por zonas fijas para documentos con datos variables |
| 3.10 Window-Viewport | Matriz canónica→viewport unitario; Canvas con DPR y redimensionamiento | DPI físico de captura y referencia real |
| 3.11 Verificación geométrica | Áreas, punto-en-polígono, intersección de segmentos observados sintéticos, recorte y frustum planar con calibración | Patrones reales y validación de visibilidad física; hologramas no verificables en una foto RGB |

### 17.2 Limitaciones y aceptación pendiente

El sistema puede devolver No concluyente por mala captura o registro débil; una puntuación baja no prueba falsificación. Los umbrales son provisionales y las métricas globales no validan la identidad. Se requiere validar fotos físicas, calibrar la cámara, medir resultados con muestras independientes y revisar los criterios de aceptación de las cuatro HU desde Ubuntu/WSL. La detección física de hologramas e IR requiere condiciones o sensores especiales. Los archivos privados no deben compartirse ni publicarse.

## 18. Fuentes documentales

- Ing. Abraham Mamani Veliz, *Proyectos integradores*, Propuesta 1, archivo `proyectosParcial2.html` (04/11/2026).
- Informe y código inicial del compañero, repositorio `4l3x4nd3r4u1/autenticacion-documental`, ZIP entregado por el equipo.

- [Decreto Supremo N.º 4924 — SEGIP](https://www.segip.gob.bo/wp-content/uploads/2025/09/Decreto-Supremo-No-4924-26-de-abril-de-2023.pdf)
- [Reseña histórica del SEGIP](https://www.segip.gob.bo/wp-content/uploads/2025/10/Resena-historica-SEGIP.pdf)
- [Presentación institucional del SEGIP 2025](https://www.segip.gob.bo/fuent/2025/10/RPC_inicial_-2025.pdf)


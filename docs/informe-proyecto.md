# Informe del proyecto

## Sistema de Autenticación de Documentos Oficiales

### 1. Iniciativa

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
- Análisis del anverso de una cédula de identidad de referencia.
- Corrección de perspectiva mediante homografía.
- Orientación automática de la tarjeta.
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
- Corrección avanzada de curvatura.
- Gestión multiusuario y despliegue productivo.
- Reporte descargable completo, correspondiente a la HU04 pendiente.

## 5. Factibilidad

### 5.1 Factibilidad técnica

El prototipo utiliza herramientas de código abierto:

| Componente | Tecnología | Uso |
|---|---|---|
| Interfaz | React y Vite | Carga, consulta y visualización |
| API | Python y Flask | Recepción y coordinación del análisis |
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

La pose se estima de forma aproximada mediante `solvePnP` y se expresa con un ángulo de inclinación y un cuaternio. Sin calibración de cámara, el valor es experimental.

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
Registro afín con ORB y RANSAC
        ↓
Gradientes + correlación + SVD
        ↓
Verificación de regiones fijas
        ↓
Score + razones + mapa de calor
```

Si la alineación afín no es confiable, el sistema la rechaza y devuelve `No concluyente` en lugar de mostrar una transformación inválida.

## 8. Épica y requisitos funcionales

### Épica 1 — Gestionar y analizar fotografías documentales

El operador necesita registrar fotografías, consultarlas y analizar una selección frente a una referencia documental para obtener evidencia de compatibilidad.

| Requisito | Descripción | HU | Estado |
|---|---|---|---|
| RF01 | Registrar una fotografía documental | HU01 | Implementado |
| RF02 | Consultar y seleccionar fotografías registradas | HU02 | Implementado |
| RF03 | Analizar una fotografía y explicar el resultado | HU03 | MVP implementado |
| RF04 | Consultar análisis anteriores y descargar reportes | HU04 | Pendiente |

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
- No solicitar que el usuario marque manualmente esquinas o anomalías.

**Valor:** entrega el resultado principal y evidencia para revisarlo.

### HU04 — Consultar los análisis realizados y descargar sus reportes

**Como** encargado de verificar documentos, **quiero** consultar análisis anteriores y descargar sus reportes **para** documentar las revisiones realizadas.

**Criterios de aceptación pendientes:**

- Mostrar los análisis realizados junto con fecha, score y estado.
- Permitir abrir nuevamente el resultado.
- Descargar un reporte JSON o HTML.
- Incluir imágenes, métricas, razones y transformaciones.

**Valor:** permite conservar y compartir evidencia del análisis.

## 10. Criterios INVEST

Las HUs están formuladas alrededor de resultados de usuario y no de tareas internas. Registrar una fotografía aporta conservar evidencia; consultarla aporta localizarla; analizarla aporta la decisión explicada; y descargar el reporte aporta trazabilidad.

Las fases matemáticas, endpoints y funciones de OpenCV son tareas internas para cumplir HU03. No se presentan como HUs separadas porque calcular una homografía o generar un mapa de calor no constituye por sí solo una necesidad completa del operador.

## 11. Product backlog

| Prioridad | Elemento | Resultado esperado | Estado |
|---|---|---|---|
| Alta | HU01 | Registrar y validar fotografías | Completado |
| Alta | HU02 | Listar y visualizar fotografías | Completado |
| Alta | HU03 | Analizar y explicar compatibilidad | MVP completado |
| Alta | Mejorar la detección en fotografías difíciles | Reducir falsos `No concluyente` | Pendiente |
| Media | HU04 | Consultar y descargar reportes | Pendiente |
| Media | Calibrar score y umbrales | Medir falsos positivos y negativos | Pendiente |
| Baja | Corrección de lente | Usar calibración real de cámara | Experimental |
| Baja | Corrección de curvatura | Probar documentos doblados | Experimental |

## 12. Plan de sprints

### Sprint 1 — Registro y consulta

- Preparar Flask, React y persistencia local.
- Implementar HU01.
- Implementar HU02.
- Validar carga, almacenamiento, listado y visualización.

### Sprint 2 — Análisis matemático

- Incorporar la referencia didáctica.
- Implementar homografía.
- Implementar orientación automática.
- Implementar registro afín.
- Implementar score y mapa de calor.
- Implementar HU03.

### Sprint 3 — Validación y trazabilidad

- Probar fotografías inclinadas.
- Validar regiones fijas.
- Revisar resultados `No concluyente`.
- Implementar HU04.
- Exportar reportes.

### Sprint Review

Demostrar el flujo completo:

```text
Registrar → Consultar → Seleccionar para analizar → Analizar → Revisar evidencia
```

### Retrospectiva

Revisar:

- qué falló en la detección de esquinas;
- qué fotografías produjeron resultados no concluyentes;
- si el score coincide con la evidencia visual;
- qué tareas deben priorizarse para la siguiente iteración.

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
  └── Descargar reporte (pendiente)
```

### 13.2 Vista estática

```text
React/Vite
    ↓ HTTP
Flask
    ├── Registro y consulta de fotografías
    ├── Coordinación del análisis
    └── Servido de evidencias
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
5. Flask carga la fotografía y la referencia.
6. OpenCV corrige, alinea y compara.
7. Flask guarda las evidencias y devuelve JSON.
8. React muestra score, razones, imágenes y matrices.
```

## 14. Pruebas TDD

Las pruebas automatizadas cubren actualmente:

- disponibilidad del backend;
- registro de imagen válida;
- rechazo de archivo sin imagen;
- rechazo de extensión no permitida;
- rechazo de contenido inválido;
- rechazo de imagen pequeña;
- listado de fotografías;
- servicio de miniaturas;
- análisis contra la referencia;
- rechazo de una referencia desconocida.

Resultado registrado en el entorno de desarrollo:

```text
10 passed
```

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

## 16. Definition of Done

Una HU se considera terminada cuando:

- su comportamiento está implementado;
- sus criterios de aceptación se pueden demostrar;
- tiene pruebas correspondientes;
- no introduce regresiones;
- está integrada en Git mediante un commit claro;
- sus limitaciones están documentadas.

## 17. Estado actual y limitaciones

El sistema ya permite registrar, consultar y analizar fotografías con una referencia didáctica del anverso de la cédula boliviana. La referencia fue preparada a partir de publicaciones institucionales del SEGIP y se cubrieron campos variables para no compararlos como elementos de seguridad.

La implementación todavía es experimental. Una fotografía válida puede producir `No concluyente` por desenfoque, reflejos, diferencia de referencia, ausencia de calibración o falta de coincidencias afines. El resultado no constituye una certificación legal.

## 18. Fuentes documentales

- [Decreto Supremo N.º 4924 — SEGIP](https://www.segip.gob.bo/wp-content/uploads/2025/09/Decreto-Supremo-No-4924-26-de-abril-de-2023.pdf)
- [Reseña histórica del SEGIP](https://www.segip.gob.bo/wp-content/uploads/2025/10/Resena-historica-SEGIP.pdf)
- [Presentación institucional del SEGIP 2025](https://www.segip.gob.bo/fuent/2025/10/RPC_inicial_-2025.pdf)


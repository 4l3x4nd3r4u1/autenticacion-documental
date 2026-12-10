# Sistema de Autenticación de Documentos Oficiales · v2.0

Proyecto integrador 1 — versión conjunta, preparada para Ubuntu y WSL. Conserva el motor matemático de v1.2 (FastAPI/NumPy/OpenCV, React/Canvas) y adapta las funciones de registro, galería, persistencia, regiones fijas y clasificación del proyecto de Alex. No certifica autenticidad legal. Los porcentajes son compatibilidad experimental con una referencia determinada.

## 1. Requisitos

- Ubuntu (nativo o WSL 2); Python 3.12 o 3.13 recomendado; Node.js 22 y npm recomendados.
- Conexión a Internet para instalar dependencias. No copiar `.venv` ni `node_modules` entre Windows y Linux.
- Un navegador moderno. No requiere GPU ni base de datos externa.

## 2. Instalar desde Ubuntu/WSL

Descomprime el ZIP dentro de `~/proyectos`, no dentro de `/mnt/d` si puedes evitarlo. Desde PowerShell puedes entrar con `wsl`. En Ubuntu, verifica:

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip unzip nodejs npm
python3 --version
node --version
npm --version
```

Si el Node de APT es demasiado antiguo (menor de 18), instala una versión LTS moderna mediante el método oficial de Node.js o nvm y vuelve a comprobarlo. Vite 6 y el lockfile del proyecto están preparados para Node 22.

```bash
mkdir -p ~/proyectos
cd ~/proyectos
# Sustituye esta ruta por la ubicación real del ZIP en Windows:
unzip /mnt/c/Users/TU_USUARIO/Downloads/Autenticacion_Documental_v2_0.zip
cd autenticacion-documental-v2
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pytest -q
```

Alternativa: abre `explorer.exe .` desde `~/proyectos`, copia allí el ZIP descargado y ejecuta `unzip Autenticacion_Documental_v2_0.zip`. Si tienes el proyecto en la unidad D de Windows, su ruta comienza por `/mnt/d/`.

## 3. Ejecutar

Terminal 1, desde la raíz del proyecto:

```bash
source .venv/bin/activate
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

API: http://localhost:8000/docs ; salud: http://localhost:8000/api/health.

Terminal 2, desde la raíz:

```bash
cd frontend
npm ci
npm run build
npm run dev
```

Abre http://localhost:5173 en el navegador de Windows o Linux. En WSL 2 normalmente funciona el reenvío de localhost. Mantén ambas terminales abiertas. El proxy de Vite lleva `/api` a `127.0.0.1:8000`. No necesitas CORS ni exponer el backend a la LAN. Usa `Ctrl+C` para detenerlos. Si el navegador no carga, revisa que WSL esté activo y que el puerto 5173 esté libre (`ss -ltnp | grep 5173`).

**Pruebas desde el celular:** en Linux nativo, solo con muestras didácticas y una red de confianza, puedes iniciar Vite con `npm run dev -- --host 0.0.0.0` y abrir `http://IP_LINUX:5173`. En WSL 2 con NAT, el teléfono no llega necesariamente a la IP de WSL; el acceso desde Windows por localhost no implica acceso desde el celular. Para probar LAN, revisa primero el modo de red de WSL y la configuración del firewall del host; no desactives el firewall ni publiques el sistema en Internet. El MVP no tiene autenticación. Por defecto los servicios escuchan solo en loopback.

## 4. Flujo de la aplicación

1. Inicio: contadores de fotografías, análisis y referencias.
2. Registrar fotografía: acepta JPG/JPEG/PNG, máximo 10 MB, mínimo 200 px por lado y máximo 24 MP; consentimiento de uso en la interfaz.
3. Documentos registrados: galería persistente; abre una fotografía sin iniciar procesamiento o elige Analizar.
4. Analizar documento: selecciona referencia y fotografía. Detección automática; si falla, marca cuatro esquinas manualmente (alternativa acordada respecto del informe original). Puedes aportar calibración JSON.
5. Resultado: compatibilidad experimental, clasificación, motivos, matrices, imágenes y mapa de anomalías; no concluyente cuando falta evidencia.
6. Historial: reabre un análisis por fecha, referencia y estado. Descarga JSON que incluye las imágenes de evidencia codificadas en base64 y métricas.
7. Referencias: muestra didáctica y cédula experimental disponibles; pasaporte pendiente de muestra autorizada.

## 5. Primera prueba y validación de la integración

En Inicio pulsa **Cargar prueba de 30°**, después **Analizar documento**. La muestra se guarda en la galería. La calibración y las cuatro esquinas conocidas se cargan automáticamente. Debes ver una inclinación cercana a 30°, una puntuación próxima a 94% (puede variar por versión de OpenCV), una matriz de homografía, un cuaternio, registro afín y mapa de calor. Abre el historial y vuelve a abrir el resultado; descarga el JSON. Reinicia ambos servidores y verifica que los datos continúan.

La cédula incluida es una imagen didáctica aportada por el compañero, con campos variables cubiertos; se cubrió adicionalmente un fragmento de fecha y se excluyó esa región de las comparaciones. Para la prueba de autocomparación, registra `templates/bolivia-ci-front.png` y elige la referencia correspondiente. Esta prueba comprueba el flujo, no la exactitud sobre titulares diferentes. Para fotografías físicas usa muestras autorizadas e impresas; repite frontal, inclinada, con luz distinta y con curvatura. Evita fotografiar monitores si puedes (efecto moiré).

## 6. Estructura

```text
backend/main.py          API FastAPI
backend/storage.py       persistencia local de imágenes y JSON
backend/analysis.py      coordinación del pipeline matemático
backend/geometry.py      coordenadas, homografía, pose y frustum planar
backend/forensics.py     registro, gradientes, correlación, SVD y anomalías
backend/references.py    catálogo de referencias
backend/demo.py          generación de muestra ficticia
frontend/src/main.jsx    módulos React y Canvas API
frontend/src/style.css   diseño responsive azul marino
frontend/package-lock.json  dependencias reproducibles del frontend
templates/               muestra sintética y cédula didáctica
scripts/                 instalación de referencia y calibración de cámara
tests/                   pruebas del motor y del flujo completo
docs/                    informe actualizado y planificación Scrum
data/                    evidencia privada, creada al ejecutar
```

## 7. Pasaporte boliviano (prioridad del docente)

El catálogo incluye la entrada `bol-passport`, pero no contiene una plantilla de pasaporte auténtico. No se inventó una referencia ni se descargaron datos personales. Se requiere una imagen de referencia autorizada, ya rectificada, de la edición que se vaya a evaluar, con procedencia verificable y datos variables cubiertos.

El instalador local admite una referencia para exploración:

```bash
python scripts/install_reference.py /ruta/muestra_autorizada.png --version EDICION --source 'Procedencia y permiso de uso' --authorized
```

El catálogo pasa a disponible si ambos archivos son válidos. El resultado del pasaporte permanece sin score: falta definir y validar zonas fijas y un conjunto independiente de muestras autorizadas. La muestra no debe incluirse en Git ni en el ZIP público. No confundir el pasaporte corriente con la categoría administrativa pasaporte oficial. El enlace del catálogo apunta a la fuente pública declarada en v1.2, no a una imagen oficial incorporada.

## 8. Calibración opcional

Para 3.7/3.8, usa imágenes de un tablero de calibración, no de documentos personales: al menos 10 vistas útiles de la misma cámara, resolución, orientación y configuración. Indica las esquinas internas y tamaño físico real del cuadrado. Ejemplo si tu tablero tiene 9×6 esquinas internas y cuadrados de 25 mm:

```bash
python scripts/calibrate_camera.py /ruta/fotos-tablero --cols 9 --rows 6 --square-mm 25 --output camera.json
```

Pega el JSON en el área de calibración. Comprueba el RMS y valida con imágenes independientes. No reutilices la calibración de la muestra sintética para una cámara física. Sin parámetros fiables el sistema no reporta pose ni verifica el frustum calibrado.

## 9. Trazabilidad matemática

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

El mapa y el score no usan la corrección elástica para borrar posibles anomalías. Los documentos reales se comparan solo en zonas fijas configuradas; no se valida la autenticidad de nombres, números o rostros. Las clasificaciones se basan en umbrales experimentales, no calibrados. El análisis JPEG es un indicador diagnóstico, no una prueba aislada de manipulación. La cobertura de métricas no es porcentaje de documento visible: la visibilidad de regiones se reporta aparte.

## 10. Scrum, pruebas y pendientes

Conservar las 4 HU del informe de Alex: HU01 registro, HU02 consulta, HU03 análisis (incluye los 11 puntos como tareas técnicas), HU04 historial y reporte. Se añade el catálogo como criterio de HU03 en lugar de crear una HU innecesaria. Ver `docs/informe-proyecto.md` y `docs/Scrum.md`.

Pruebas ejecutadas en el entorno Linux de integración con Python 3.13.5, OpenCV 4.13 y FastAPI 0.128.2: **25 aprobadas**. Incluyen 10 de regresión v1.2 y 15 adicionales (incluidos casos parametrizados) de persistencia, validación de archivos, análisis, máscaras, exportación, frustum, registro local y deformación. La sintaxis JSX se comprobó sin errores mediante el compilador TypeScript; no se pudo descargar npm en el entorno de integración, por lo que `npm ci`, `npm run build` y la validación visual en tu WSL siguen pendientes. No equivale a TDD demostrado por historial Git. No se ha hecho push ni merge.

Prioridades restantes: validar WSL y Linux de Alex; probar fotos físicas del celular (BUG-001 no cerrado); referencia autorizada de pasaporte y comparación entre distintos ejemplares; medir falsos positivos/negativos y ajustar umbrales; validar los requisitos físicos del HTML; completar evidencias y revisar el informe con ambos integrantes.

## 11. Privacidad y colaboración

`data/` está excluida de Git. Guarda originales y resultados solo localmente; no subas documentos personales ni compartas los JSON que contengan imágenes sin consentimiento. El usuario del sistema operativo es el único control de acceso de esta demo; no está preparada para producción. Para borrar toda la evidencia de una instalación de prueba, detén el servidor, revisa que estés en la raíz correcta y elimina exclusivamente el contenido de `data/` que ya no necesites. Puedes configurar otra carpeta privada mediante `DOCUMENT_DATA_DIR`. No copies archivos de entornos virtuales de Windows. Para compartir el código, comprime el proyecto sin `data`, `.venv`, `node_modules`, `dist`, cachés ni referencias privadas.

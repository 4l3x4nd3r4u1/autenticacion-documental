# Sistema de Autenticación de Documentos Oficiales

Proyecto nuevo para construir, por incrementos, un prototipo de compatibilidad documental.

## Alcance inicial

La primera entrega implementa HU01, HU02 y una primera versión de HU03: registrar fotografías documentales, consultarlas y analizarlas contra una referencia didáctica.

La HU01 permite:

- recibir una imagen JPG o PNG;
- validar que sea una imagen legible;
- conservarla con un identificador único;
- registrar nombre, fecha, dimensiones y estado `Pendiente`.
- consultar las fotografías registradas y mostrar una miniatura.

Las fotografías cargadas y sus metadatos se guardan localmente y no se incluyen en Git.

## Tecnologías

- Backend: Python y Flask.
- Validación de imágenes: NumPy y OpenCV.
- Frontend: React, que se incorporará después con una interfaz mínima.

## Ejecutar el backend

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

La API queda disponible en `http://127.0.0.1:5000`.

## Probar

```bash
python -m pytest -q
```

## Endpoints de HU01 y HU02

`POST /api/images` recibe el campo multipart `image`.

Respuesta exitosa: `201 Created`, con el identificador de la fotografía y estado `Pendiente`.

`GET /api/images` devuelve las fotografías registradas, ordenadas desde la más reciente.

`GET /api/images/<id>/file` sirve la imagen registrada para mostrar su miniatura.

`POST /api/images/<id>/analyze` analiza la fotografía contra la referencia `bolivia-ci-front`.

El análisis genera una corrección de perspectiva, una alineación afín, gradientes, correlación, comparación SVD, regiones geométricas, score experimental y tres imágenes de evidencia. Los resultados se guardan localmente en `data/analysis/` y no se suben a Git.

`GET /api/health` comprueba que el backend esté disponible.

## Ejecutar el frontend mínimo

En otra terminal, con el backend activo:

```bash
cd frontend
npm install
npm run dev
```

Abrir `http://127.0.0.1:5173`. Esta primera interfaz permite registrar fotografías y consultar la lista con sus miniaturas.

## Limitaciones actuales

El score expresa compatibilidad experimental con la referencia disponible y no certifica autenticidad legal. La referencia de cédula es didáctica, tiene campos variables cubiertos y utiliza únicamente regiones fijas para la comparación.


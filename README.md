# Sistema de Autenticación de Documentos Oficiales

Proyecto nuevo para construir, por incrementos, un prototipo de compatibilidad documental.

## Alcance inicial

La primera entrega implementa la HU01 y la HU02: registrar fotografías documentales y consultarlas para seleccionar una posteriormente.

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

Todavía no se analiza la autenticidad ni se genera score. Esas capacidades pertenecen a la HU03 y se implementarán después.


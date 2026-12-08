# Sistema de Autenticación de Documentos Oficiales

Proyecto nuevo para construir, por incrementos, un prototipo de compatibilidad documental.

## Alcance inicial

La primera entrega implementa la HU01: registrar una fotografía documental para analizarla posteriormente.

La HU01 permite:

- recibir una imagen JPG o PNG;
- validar que sea una imagen legible;
- conservarla con un identificador único;
- registrar nombre, fecha, dimensiones y estado `Pendiente`.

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

## Endpoint de la HU01

`POST /api/images` recibe el campo multipart `image`.

Respuesta exitosa: `201 Created`, con el identificador de la fotografía y estado `Pendiente`.

`GET /api/health` comprueba que el backend esté disponible.

## Limitaciones actuales

Todavía no se analiza la autenticidad ni se genera score. Esas capacidades pertenecen a la HU03 y se implementarán después de completar el registro y consulta de fotografías.


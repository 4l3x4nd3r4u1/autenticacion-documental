from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import cv2
import numpy as np
from flask import Flask, jsonify, request, send_from_directory
from werkzeug.utils import secure_filename
from werkzeug.exceptions import HTTPException

from .analysis import AnalysisError, analyze_document


ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MIN_IMAGE_SIDE = 200


def create_app(test_config: dict | None = None) -> Flask:
    """Crear la aplicación Flask con la configuración indicada."""

    project_root = Path(__file__).resolve().parents[1]
    app = Flask(__name__)
    app.config.from_mapping(
        UPLOAD_DIR=project_root / "data" / "uploads",
        METADATA_DIR=project_root / "data" / "metadata",
        ANALYSIS_DIR=project_root / "data" / "analysis",
        REFERENCE_DIR=project_root / "references",
        MAX_IMAGE_BYTES=MAX_IMAGE_BYTES,
        MIN_IMAGE_SIDE=MIN_IMAGE_SIDE,
    )
    if test_config:
        app.config.update(test_config)

    Path(app.config["UPLOAD_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["METADATA_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["ANALYSIS_DIR"]).mkdir(parents=True, exist_ok=True)

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok"})

    @app.errorhandler(Exception)
    def handle_api_exception(error):
        if isinstance(error, HTTPException):
            return error
        if request.path.startswith("/api/"):
            app.logger.exception("Error interno en %s", request.path)
            return _error("Error interno durante la operación.", 500)
        raise error

    @app.post("/api/images")
    def register_image():
        uploaded_file = request.files.get("image")
        if uploaded_file is None:
            return _error("Debe enviar una imagen en el campo 'image'.", 400)

        original_name = secure_filename(uploaded_file.filename or "")
        if not original_name:
            return _error("El archivo debe tener un nombre válido.", 400)

        extension = Path(original_name).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            return _error("Solo se aceptan imágenes JPG, JPEG o PNG.", 415)

        image_bytes = uploaded_file.read(app.config["MAX_IMAGE_BYTES"] + 1)
        if len(image_bytes) > app.config["MAX_IMAGE_BYTES"]:
            return _error("La imagen supera el límite de 10 MB.", 413)

        image_array = np.frombuffer(image_bytes, dtype=np.uint8)
        decoded_image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)
        if decoded_image is None:
            return _error("El archivo no contiene una imagen válida.", 400)

        height, width = decoded_image.shape[:2]
        if min(width, height) < app.config["MIN_IMAGE_SIDE"]:
            return _error(
                f"La imagen debe tener al menos {app.config['MIN_IMAGE_SIDE']} píxeles por lado.",
                422,
            )

        image_id = uuid4().hex
        stored_name = f"{image_id}{extension}"
        image_path = Path(app.config["UPLOAD_DIR"]) / stored_name
        metadata_path = Path(app.config["METADATA_DIR"]) / f"{image_id}.json"

        metadata = {
            "id": image_id,
            "original_name": original_name,
            "stored_name": stored_name,
            "content_type": uploaded_file.content_type or "application/octet-stream",
            "width": int(width),
            "height": int(height),
            "size_bytes": len(image_bytes),
            "status": "Pendiente",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        try:
            image_path.write_bytes(image_bytes)
            metadata_path.write_text(
                json.dumps(metadata, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
            if image_path.exists():
                image_path.unlink()
            return _error("No se pudo guardar la fotografía.", 500)

        return jsonify(metadata), 201

    @app.get("/api/images")
    def list_images():
        """Listar las fotografías registradas para su posterior selección."""

        metadata_dir = Path(app.config["METADATA_DIR"])
        images = []
        for metadata_path in metadata_dir.glob("*.json"):
            try:
                metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue

            metadata["file_url"] = f"/api/images/{metadata['id']}/file"
            images.append(metadata)

        images.sort(key=lambda item: item.get("created_at", ""), reverse=True)
        return jsonify({"items": images, "total": len(images)})

    @app.get("/api/images/<image_id>/file")
    def get_image_file(image_id: str):
        """Servir una fotografía registrada para mostrar su miniatura."""

        if len(image_id) != 32 or any(character not in "0123456789abcdef" for character in image_id):
            return _error("La fotografía no existe.", 404)

        metadata_path = Path(app.config["METADATA_DIR"]) / f"{image_id}.json"
        if not metadata_path.is_file():
            return _error("La fotografía no existe.", 404)

        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return _error("No se pudieron leer los metadatos de la fotografía.", 500)

        image_path = Path(app.config["UPLOAD_DIR"]) / metadata["stored_name"]
        if not image_path.is_file():
            return _error("El archivo de la fotografía no existe.", 404)

        return send_from_directory(image_path.parent, image_path.name)

    @app.post("/api/images/<image_id>/analyze")
    def analyze_image(image_id: str):
        """Analizar una fotografía registrada contra una referencia."""

        if not _is_valid_id(image_id):
            return _error("La fotografía no existe.", 404)

        metadata_path = Path(app.config["METADATA_DIR"]) / f"{image_id}.json"
        if not metadata_path.is_file():
            return _error("La fotografía no existe.", 404)

        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return _error("No se pudieron leer los metadatos de la fotografía.", 500)

        image_path = Path(app.config["UPLOAD_DIR"]) / metadata["stored_name"]
        if not image_path.is_file():
            return _error("El archivo de la fotografía no existe.", 404)

        body = request.get_json(silent=True) or {}
        reference_id = body.get("reference_id", "bolivia-ci-front")
        analysis_id = uuid4().hex
        analysis_dir = Path(app.config["ANALYSIS_DIR"])
        artifact_dir = analysis_dir / analysis_id

        try:
            result = analyze_document(
                image_path,
                Path(app.config["REFERENCE_DIR"]),
                artifact_dir,
                analysis_id,
                reference_id,
            )
        except AnalysisError as error:
            return _error(str(error), 422)

        result["analyzed_at"] = datetime.now(timezone.utc).isoformat()
        result["artifacts"] = {
            name: f"/api/analyses/{analysis_id}/{filename}"
            for name, filename in result["artifacts"].items()
        }
        (analysis_dir / f"{analysis_id}.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        metadata["status"] = result["status"]
        metadata["last_analysis_id"] = analysis_id
        metadata["last_score"] = result["score"]
        metadata_path.write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return jsonify(result)

    @app.get("/api/analyses/<analysis_id>/<artifact_name>")
    def get_analysis_artifact(analysis_id: str, artifact_name: str):
        if not _is_valid_id(analysis_id) or artifact_name not in {
            "rectified.png",
            "aligned.png",
            "heatmap.png",
        }:
            return _error("El resultado solicitado no existe.", 404)

        artifact_path = Path(app.config["ANALYSIS_DIR"]) / analysis_id / artifact_name
        if not artifact_path.is_file():
            return _error("El resultado solicitado no existe.", 404)
        return send_from_directory(artifact_path.parent, artifact_path.name)

    return app


def _error(message: str, status_code: int):
    return jsonify({"error": message}), status_code


def _is_valid_id(value: str) -> bool:
    return len(value) == 32 and all(character in "0123456789abcdef" for character in value)


import io
import json

import cv2
import numpy as np
import pytest

from backend.app import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "UPLOAD_DIR": tmp_path / "uploads",
            "METADATA_DIR": tmp_path / "metadata",
        }
    )
    with app.test_client() as test_client:
        yield test_client


def make_png(width=320, height=240):
    image = np.full((height, width, 3), 220, dtype=np.uint8)
    success, encoded = cv2.imencode(".png", image)
    assert success
    return encoded.tobytes()


def test_health(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_register_valid_image_and_save_metadata(client, tmp_path):
    response = client.post(
        "/api/images",
        data={
            "image": (io.BytesIO(make_png()), "documento.png", "image/png"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 201
    payload = response.get_json()
    assert payload["original_name"] == "documento.png"
    assert payload["status"] == "Pendiente"
    assert payload["width"] == 320
    assert payload["height"] == 240

    stored_image = tmp_path / "uploads" / payload["stored_name"]
    stored_metadata = tmp_path / "metadata" / f"{payload['id']}.json"
    assert stored_image.is_file()
    assert stored_metadata.is_file()
    assert json.loads(stored_metadata.read_text(encoding="utf-8"))["id"] == payload["id"]


def test_register_rejects_missing_image(client):
    response = client.post("/api/images")

    assert response.status_code == 400
    assert "image" in response.get_json()["error"]


def test_register_rejects_unsupported_extension(client):
    response = client.post(
        "/api/images",
        data={"image": (io.BytesIO(b"texto"), "documento.pdf")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 415


def test_register_rejects_invalid_image_content(client):
    response = client.post(
        "/api/images",
        data={"image": (io.BytesIO(b"no es una imagen"), "documento.png")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 400


def test_register_rejects_small_image(client):
    response = client.post(
        "/api/images",
        data={
            "image": (
                io.BytesIO(make_png(width=100, height=100)),
                "documento.png",
                "image/png",
            )
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 422


def test_list_registered_images_and_serve_preview(client):
    upload_response = client.post(
        "/api/images",
        data={
            "image": (io.BytesIO(make_png()), "documento.png", "image/png"),
        },
        content_type="multipart/form-data",
    )
    image_id = upload_response.get_json()["id"]

    list_response = client.get("/api/images")

    assert list_response.status_code == 200
    payload = list_response.get_json()
    assert payload["total"] == 1
    assert payload["items"][0]["id"] == image_id
    assert payload["items"][0]["status"] == "Pendiente"
    assert payload["items"][0]["file_url"] == f"/api/images/{image_id}/file"

    preview_response = client.get(f"/api/images/{image_id}/file")

    assert preview_response.status_code == 200
    assert preview_response.mimetype == "image/png"


def test_list_images_is_empty_without_registrations(client):
    response = client.get("/api/images")

    assert response.status_code == 200
    assert response.get_json() == {"items": [], "total": 0}


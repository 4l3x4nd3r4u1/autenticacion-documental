import io
from pathlib import Path

import pytest

from backend.app import create_app
from backend.analysis import classify_result


@pytest.fixture
def analysis_client(tmp_path):
    project_root = Path(__file__).resolve().parents[1]
    app = create_app(
        {
            "TESTING": True,
            "UPLOAD_DIR": tmp_path / "uploads",
            "METADATA_DIR": tmp_path / "metadata",
            "ANALYSIS_DIR": tmp_path / "analysis",
            "REFERENCE_DIR": project_root / "references",
        }
    )
    with app.test_client() as test_client:
        yield test_client


def test_analyze_registered_image_and_serve_artifacts(analysis_client):
    reference_path = Path(__file__).resolve().parents[1] / "references" / "bolivia-ci" / "reference-front.png"
    upload_response = analysis_client.post(
        "/api/images",
        data={
            "image": (
                io.BytesIO(reference_path.read_bytes()),
                "documento.png",
                "image/png",
            )
        },
        content_type="multipart/form-data",
    )
    image_id = upload_response.get_json()["id"]

    response = analysis_client.post(
        f"/api/images/{image_id}/analyze",
        json={"reference_id": "bolivia-ci-front"},
    )

    assert response.status_code == 200
    result = response.get_json()
    assert result["analysis_id"]
    assert result["status"] in {"Compatible", "No concluyente", "Posiblemente diferente"}
    assert 0 <= result["score"] <= 100
    assert len(result["transformations"]["homography"]) == 3
    assert len(result["transformations"]["affine"]) == 2
    assert result["metrics"]["compared_pixels"] > 0
    assert result["geometry"]["regions"]

    for artifact_url in result["artifacts"].values():
        artifact_response = analysis_client.get(artifact_url)
        assert artifact_response.status_code == 200
        assert artifact_response.mimetype == "image/png"


def test_analyze_rejects_unknown_reference(analysis_client):
    reference_path = Path(__file__).resolve().parents[1] / "references" / "bolivia-ci" / "reference-front.png"
    upload_response = analysis_client.post(
        "/api/images",
        data={
            "image": (io.BytesIO(reference_path.read_bytes()), "documento.png"),
        },
        content_type="multipart/form-data",
    )
    image_id = upload_response.get_json()["id"]

    response = analysis_client.post(
        f"/api/images/{image_id}/analyze",
        json={"reference_id": "desconocida"},
    )

    assert response.status_code == 422
    assert "referencia" in response.get_json()["error"].lower()


def test_classify_does_not_reward_unrelated_image_with_high_score():
    score, status, reasons = classify_result(
        {
            "correlation": 0.04,
            "correlation_score": 0.04,
            "gradient_score": 0.86,
            "svd_score": 0.99,
        },
        {"coverage": 1.0, "clipped_regions": []},
        {
            "method": "identity",
            "inliers": 3,
            "inlier_ratio": 0.0,
            "registration_error_px": 100.0,
        },
        "contour",
    )

    assert score < 50
    assert status == "Posiblemente diferente"
    assert reasons


from __future__ import annotations

import json
import math
from pathlib import Path

import cv2
import numpy as np


class AnalysisError(Exception):
    """Error controlado durante el análisis de una fotografía."""


def analyze_document(
    capture_path: Path,
    reference_root: Path,
    artifact_dir: Path,
    analysis_id: str,
    reference_id: str = "bolivia-ci-front",
) -> dict:
    manifest, reference_image = load_reference(reference_root, reference_id)
    capture = cv2.imread(str(capture_path), cv2.IMREAD_COLOR)
    if capture is None:
        raise AnalysisError("No se pudo leer la fotografía seleccionada.")

    reference_height, reference_width = reference_image.shape[:2]
    expected_aspect = manifest["width"] / manifest["height"]
    corners, detection_method = detect_document_corners(capture, expected_aspect)
    pose = estimate_pose(corners, capture.shape[:2], manifest)

    destination = np.float32(
        [
            [0, 0],
            [reference_width - 1, 0],
            [reference_width - 1, reference_height - 1],
            [0, reference_height - 1],
        ]
    )
    homography = cv2.getPerspectiveTransform(corners.astype(np.float32), destination)
    rectified = cv2.warpPerspective(capture, homography, (reference_width, reference_height))

    affine, registration = register_affine(rectified, reference_image)
    aligned = cv2.warpAffine(rectified, affine, (reference_width, reference_height))

    fixed_mask = build_fixed_mask(manifest, (reference_height, reference_width))
    metrics = calculate_metrics(aligned, reference_image, fixed_mask)
    geometry = verify_regions(manifest, (reference_height, reference_width), detection_method)
    score, status, reasons = classify_result(
        metrics,
        geometry,
        registration,
        detection_method,
    )
    heatmap = build_heatmap(aligned, reference_image, fixed_mask)

    artifact_dir.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(artifact_dir / "rectified.png"), rectified)
    cv2.imwrite(str(artifact_dir / "aligned.png"), aligned)
    cv2.imwrite(str(artifact_dir / "heatmap.png"), heatmap)

    return {
        "analysis_id": analysis_id,
        "reference_id": reference_id,
        "status": status,
        "score": round(score, 2),
        "reasons": reasons,
        "capture": {
            "width": int(capture.shape[1]),
            "height": int(capture.shape[0]),
            "corner_detection": detection_method,
        },
        "reference": {
            "name": manifest["name"],
            "version": manifest["version"],
            "width": int(reference_width),
            "height": int(reference_height),
        },
        "transformations": {
            "homography": homography.tolist(),
            "affine": affine.tolist(),
            "rotation_deg": registration["rotation_deg"],
            "scale": registration["scale"],
        },
        "pose": pose,
        "registration": registration,
        "metrics": metrics,
        "geometry": geometry,
        "limitations": [
            "La corrección de lente no se aplicó porque no se proporcionó calibración de cámara.",
            "La compensación de curvatura no se aplicó en esta versión.",
            "El resultado expresa compatibilidad experimental y no autenticidad legal.",
        ],
        "artifacts": {
            "rectified": "rectified.png",
            "aligned": "aligned.png",
            "heatmap": "heatmap.png",
        },
    }


def load_reference(reference_root: Path, reference_id: str):
    if reference_id != "bolivia-ci-front":
        raise AnalysisError("La referencia solicitada no está disponible.")

    reference_dir = reference_root / "bolivia-ci"
    manifest_path = reference_dir / "reference-front.json"
    if not manifest_path.is_file():
        raise AnalysisError("No existe el manifiesto de la referencia documental.")

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise AnalysisError("No se pudo leer el manifiesto de la referencia.") from error

    image_path = reference_dir / manifest["image"]
    reference_image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    if reference_image is None:
        raise AnalysisError("No se pudo leer la imagen de referencia.")

    return manifest, reference_image


def detect_document_corners(image: np.ndarray, expected_aspect: float = 1.5):
    height, width = image.shape[:2]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    image_area = float(height * width)
    candidates = []

    # Se combinan umbral de luminosidad y bordes: la tarjeta suele ser más clara
    # que la superficie, pero los reflejos pueden interrumpir su contorno.
    binary_masks = [
        cv2.threshold(gray, 130, 255, cv2.THRESH_BINARY)[1],
        cv2.threshold(gray, 155, 255, cv2.THRESH_BINARY)[1],
    ]
    edge_masks = [
        cv2.Canny(blurred, 20, 100),
        cv2.Canny(blurred, 35, 120),
        cv2.Canny(blurred, 50, 150),
    ]

    for mask in binary_masks:
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        _collect_document_candidates(contours, candidates, image_area, expected_aspect)

    # La iluminación y los reflejos de una fotografía real pueden apagar parte
    # del borde. Se prueban varias sensibilidades antes de aceptar el encuadre completo.
    for edges in edge_masks:
        contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        _collect_document_candidates(contours, candidates, image_area, expected_aspect)

    if candidates:
        _, corners = min(candidates, key=lambda candidate: candidate[0])
        return orient_corners(corners, expected_aspect), "contour"

    # Una fotografía ya recortada al documento no tiene necesariamente un borde detectable.
    # En ese caso se utilizan sus límites completos y se informa en el diagnóstico.
    return (
        np.float32(
            [[0, 0], [width - 1, 0], [width - 1, height - 1], [0, height - 1]]
        ),
        "image_bounds",
    )


def _collect_document_candidates(contours, candidates, image_area, expected_aspect):
    expected_ratio = max(expected_aspect, 1 / expected_aspect)
    for contour in sorted(contours, key=cv2.contourArea, reverse=True):
        perimeter = cv2.arcLength(contour, True)
        if perimeter == 0:
            continue
        approximation = cv2.approxPolyDP(contour, 0.02 * perimeter, True)
        area = cv2.contourArea(approximation)
        if len(approximation) != 4 or area < image_area * 0.12 or area >= image_area * 0.95:
            continue
        if not cv2.isContourConvex(approximation):
            continue
        corners = order_points(approximation.reshape(4, 2))
        width = (np.linalg.norm(corners[1] - corners[0]) + np.linalg.norm(corners[2] - corners[3])) / 2
        height = (np.linalg.norm(corners[3] - corners[0]) + np.linalg.norm(corners[2] - corners[1])) / 2
        detected_ratio = max(width / max(height, 1e-6), height / max(width, 1e-6))
        aspect_error = abs(math.log(max(detected_ratio, 1e-6) / expected_ratio))
        candidates.append((aspect_error, corners))


def orient_corners(corners: np.ndarray, expected_aspect: float) -> np.ndarray:
    top_width = np.linalg.norm(corners[1] - corners[0])
    bottom_width = np.linalg.norm(corners[2] - corners[3])
    left_height = np.linalg.norm(corners[3] - corners[0])
    right_height = np.linalg.norm(corners[2] - corners[1])
    detected_aspect = ((top_width + bottom_width) / 2) / ((left_height + right_height) / 2)

    if detected_aspect < expected_aspect:
        return np.roll(corners, -1, axis=0)
    return corners


def order_points(points: np.ndarray) -> np.ndarray:
    ordered = np.zeros((4, 2), dtype=np.float32)
    sums = points.sum(axis=1)
    differences = np.diff(points, axis=1).ravel()
    ordered[0] = points[np.argmin(sums)]
    ordered[2] = points[np.argmax(sums)]
    ordered[1] = points[np.argmin(differences)]
    ordered[3] = points[np.argmax(differences)]
    return ordered


def register_affine(capture: np.ndarray, reference: np.ndarray):
    capture_gray = cv2.cvtColor(capture, cv2.COLOR_BGR2GRAY)
    reference_gray = cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY)
    orb = cv2.ORB_create(nfeatures=1500)
    capture_keypoints, capture_descriptors = orb.detectAndCompute(capture_gray, None)
    reference_keypoints, reference_descriptors = orb.detectAndCompute(reference_gray, None)

    identity = np.float32([[1, 0, 0], [0, 1, 0]])
    if capture_descriptors is None or reference_descriptors is None:
        return identity, _registration_stats(0, 0, 100.0, "identity")

    matcher = cv2.BFMatcher(cv2.NORM_HAMMING)
    pairs = matcher.knnMatch(capture_descriptors, reference_descriptors, k=2)
    good_matches = [first for first, second in pairs if first.distance < 0.75 * second.distance]
    if len(good_matches) < 4:
        return identity, _registration_stats(len(good_matches), 0, 100.0, "identity")

    source_points = np.float32([capture_keypoints[m.queryIdx].pt for m in good_matches])
    destination_points = np.float32([reference_keypoints[m.trainIdx].pt for m in good_matches])
    affine, inlier_mask = cv2.estimateAffine2D(
        source_points,
        destination_points,
        method=cv2.RANSAC,
        ransacReprojThreshold=5.0,
        maxIters=2000,
        confidence=0.99,
    )
    if affine is None or inlier_mask is None:
        return identity, _registration_stats(len(good_matches), 0, 100.0, "identity")

    inliers = inlier_mask.ravel().astype(bool)
    projected = cv2.transform(source_points.reshape(-1, 1, 2), affine).reshape(-1, 2)
    errors = np.linalg.norm(projected - destination_points, axis=1)
    inlier_error = float(np.median(errors[inliers])) if np.any(inliers) else 100.0
    inlier_count = int(inliers.sum())
    linear_part = affine[:, :2]
    scale = float((np.linalg.norm(linear_part[:, 0]) + np.linalg.norm(linear_part[:, 1])) / 2)
    rotation = float(np.degrees(np.arctan2(linear_part[1, 0], linear_part[0, 0])))
    inlier_ratio = inlier_count / max(len(good_matches), 1)
    if (
        inlier_count < 6
        or inlier_ratio < 0.5
        or not 0.8 <= scale <= 1.2
        or abs(rotation) > 20
    ):
        return identity, _registration_stats(len(good_matches), inlier_count, 100.0, "identity")

    stats = _registration_stats(
        len(good_matches), inlier_count, inlier_error, "orb-ransac"
    )
    stats["rotation_deg"] = round(
        rotation, 4
    )
    stats["scale"] = round(scale, 4)
    return affine.astype(np.float32), stats


def _registration_stats(matches: int, inliers: int, error: float, method: str):
    matrix = np.eye(2, dtype=np.float32)
    return {
        "method": method,
        "matches": matches,
        "inliers": inliers,
        "inlier_ratio": round(inliers / matches, 4) if matches else 0.0,
        "registration_error_px": round(float(error), 4),
        "rotation_deg": 0.0,
        "scale": 1.0,
        "matrix_basis": matrix.tolist(),
    }


def build_fixed_mask(manifest: dict, shape: tuple[int, int]) -> np.ndarray:
    mask = np.zeros(shape, dtype=np.uint8)
    for region in manifest.get("regions", []):
        if region.get("kind") != "fixed":
            continue
        polygon = np.array(region["polygon"], dtype=np.int32)
        cv2.fillPoly(mask, [polygon], 255)
    if not np.any(mask):
        raise AnalysisError("La referencia no contiene regiones fijas para comparar.")
    return mask


def calculate_metrics(capture: np.ndarray, reference: np.ndarray, mask: np.ndarray):
    capture_gray = cv2.cvtColor(capture, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    reference_gray = cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    selected = mask > 0
    capture_values = capture_gray[selected]
    reference_values = reference_gray[selected]

    if capture_values.std() < 1e-6 or reference_values.std() < 1e-6:
        correlation = 0.0
    else:
        correlation = float(np.corrcoef(capture_values, reference_values)[0, 1])
    # Una correlación cercana a cero no representa compatibilidad media.
    # Solo la correlación positiva aporta evidencia a favor de la referencia.
    correlation_score = _unit_score(correlation)

    capture_gradient = _gradient_magnitude(capture_gray)
    reference_gradient = _gradient_magnitude(reference_gray)
    gradient_score = _unit_score(1.0 - float(np.mean(np.abs(capture_gradient[selected] - reference_gradient[selected]))))

    small_capture = cv2.resize(capture_gray * selected, (80, 52))
    small_reference = cv2.resize(reference_gray * selected, (80, 52))
    capture_singular_values = np.linalg.svd(small_capture, compute_uv=False)
    reference_singular_values = np.linalg.svd(small_reference, compute_uv=False)
    capture_singular_values /= np.linalg.norm(capture_singular_values) + 1e-8
    reference_singular_values /= np.linalg.norm(reference_singular_values) + 1e-8
    svd_score = _unit_score(float(np.dot(capture_singular_values, reference_singular_values)))

    return {
        "correlation": round(correlation, 4),
        "correlation_score": round(correlation_score, 4),
        "gradient_score": round(gradient_score, 4),
        "svd_score": round(svd_score, 4),
        "compared_pixels": int(selected.sum()),
    }


def _gradient_magnitude(gray: np.ndarray) -> np.ndarray:
    horizontal = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    vertical = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    magnitude = cv2.magnitude(horizontal, vertical)
    return cv2.normalize(magnitude, None, 0.0, 1.0, cv2.NORM_MINMAX)


def verify_regions(manifest: dict, shape: tuple[int, int], detection_method: str):
    height, width = shape
    regions = []
    for region in manifest.get("regions", []):
        polygon = np.array(region["polygon"], dtype=np.float32)
        visible = bool(
            np.all(polygon[:, 0] >= 0)
            and np.all(polygon[:, 0] < width)
            and np.all(polygon[:, 1] >= 0)
            and np.all(polygon[:, 1] < height)
        )
        regions.append(
            {
                "id": region["id"],
                "name": region["name"],
                "visible": visible,
                "clipped": not visible,
                "coverage": 1.0 if visible else 0.0,
            }
        )

    coverage = float(np.mean([item["coverage"] for item in regions])) if regions else 0.0
    if detection_method == "image_bounds":
        coverage *= 0.85
    return {
        "regions": regions,
        "coverage": round(coverage, 4),
        "clipped_regions": [item["id"] for item in regions if item["clipped"]],
    }


def classify_result(metrics, geometry, registration, detection_method):
    score = 100.0 * (
        0.35 * metrics["correlation_score"]
        + 0.25 * metrics["gradient_score"]
        + 0.25 * metrics["svd_score"]
        + 0.15 * geometry["coverage"]
    )
    reliable_registration = _has_reliable_registration(registration)

    # Gradientes y valores singulares describen estructura general de una
    # imagen; por sí solos no demuestran que pertenezca al documento.
    if not reliable_registration:
        score *= 0.75
    if not reliable_registration and metrics["correlation"] < 0.10:
        score = min(score, 39.0)

    reasons = []
    if detection_method == "image_bounds":
        reasons.append("No se detectó un borde completo; se usaron los límites de la fotografía.")
    if not reliable_registration:
        reasons.append("No hubo suficientes coincidencias para confirmar la alineación afín.")
    if registration["registration_error_px"] > 12:
        reasons.append("El error de alineación es alto.")
    if metrics["correlation_score"] < 0.65:
        reasons.append("La correlación visual en las regiones fijas es baja.")
    if metrics["gradient_score"] < 0.60:
        reasons.append("Los gradientes de las regiones fijas presentan diferencias relevantes.")
    if geometry["clipped_regions"]:
        reasons.append("Hay regiones de referencia fuera del área visible.")
    if not reasons:
        reasons.append("Las regiones fijas presentan compatibilidad visual y geométrica.")

    if (
        score >= 75
        and reliable_registration
    ):
        status = "Compatible"
    elif score >= 50:
        status = "No concluyente"
    else:
        status = "Posiblemente diferente"
    return score, status, reasons


def _has_reliable_registration(registration: dict) -> bool:
    return (
        registration["method"] == "orb-ransac"
        and registration["inliers"] >= 6
        and registration["inlier_ratio"] >= 0.5
        and registration["registration_error_px"] <= 12
    )


def build_heatmap(capture: np.ndarray, reference: np.ndarray, mask: np.ndarray):
    capture_gray = cv2.cvtColor(capture, cv2.COLOR_BGR2GRAY)
    reference_gray = cv2.cvtColor(reference, cv2.COLOR_BGR2GRAY)
    difference = cv2.absdiff(capture_gray, reference_gray)
    difference[mask == 0] = 0
    heatmap = cv2.applyColorMap(difference, cv2.COLORMAP_JET)
    overlay = cv2.addWeighted(capture, 0.68, heatmap, 0.32, 0)
    overlay[mask == 0] = capture[mask == 0]
    return overlay


def estimate_pose(corners: np.ndarray, image_shape: tuple[int, int], manifest: dict):
    height, width = image_shape
    physical_width = float(manifest.get("physical_width_cm", 8.5))
    physical_height = float(manifest.get("physical_height_cm", 5.5))
    object_points = np.float32(
        [
            [0, 0, 0],
            [physical_width, 0, 0],
            [physical_width, physical_height, 0],
            [0, physical_height, 0],
        ]
    )
    focal_length = float(max(width, height))
    camera_matrix = np.float64(
        [[focal_length, 0, width / 2], [0, focal_length, height / 2], [0, 0, 1]]
    )
    success, rotation_vector, _ = cv2.solvePnP(
        object_points,
        corners.astype(np.float32),
        camera_matrix,
        np.zeros((4, 1)),
        flags=cv2.SOLVEPNP_IPPE,
    )
    if not success:
        return {"available": False, "reason": "No se pudo estimar la pose."}

    rotation_matrix, _ = cv2.Rodrigues(rotation_vector)
    normal = rotation_matrix @ np.array([0.0, 0.0, 1.0])
    tilt = math.degrees(math.acos(float(np.clip(abs(normal[2]), -1.0, 1.0))))
    return {
        "available": True,
        "calibrated": False,
        "tilt_deg": round(tilt, 3),
        "quaternion_xyzw": [round(value, 6) for value in quaternion_from_matrix(rotation_matrix)],
    }


def quaternion_from_matrix(matrix: np.ndarray):
    trace = float(np.trace(matrix))
    if trace > 0:
        scale = math.sqrt(trace + 1.0) * 2
        w = 0.25 * scale
        x = (matrix[2, 1] - matrix[1, 2]) / scale
        y = (matrix[0, 2] - matrix[2, 0]) / scale
        z = (matrix[1, 0] - matrix[0, 1]) / scale
    else:
        diagonal = np.diag(matrix)
        index = int(np.argmax(diagonal))
        next_index = (index + 1) % 3
        last_index = (index + 2) % 3
        scale = math.sqrt(max(1.0 + matrix[index, index] - matrix[next_index, next_index] - matrix[last_index, last_index,], 1e-8)) * 2
        values = [0.0, 0.0, 0.0]
        values[index] = 0.25 * scale
        values[next_index] = (matrix[next_index, index] + matrix[index, next_index]) / scale
        values[last_index] = (matrix[last_index, index] + matrix[index, last_index]) / scale
        w = (matrix[last_index, next_index] - matrix[next_index, last_index]) / scale
        x, y, z = values
    return x, y, z, w


def _unit_score(value: float) -> float:
    return float(np.clip(value, 0.0, 1.0))


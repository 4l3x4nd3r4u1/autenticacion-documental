import cv2 as cv
import numpy as np
from backend.forensics import register


def test_registration_ignores_pixels_outside_configured_regions():
    rng = np.random.default_rng(24)
    ref = rng.integers(0, 256, (360, 560, 3), dtype=np.uint8)
    mask = np.zeros(ref.shape[:2], np.uint8)
    mask[20:150, 20:240] = 255
    mask[200:340, 300:540] = 255
    modified = ref.copy()
    modified[mask == 0] = rng.integers(0, 256, modified[mask == 0].shape, dtype=np.uint8)
    original = modified.copy()
    cv.setRNGSeed(123)
    _, a, error, n = register(ref, ref, reference_mask=mask)
    cv.setRNGSeed(123)
    _, b, error2, n2 = register(modified, ref, reference_mask=mask)
    assert np.allclose(a, b)
    assert abs(error-error2) < 1e-6
    assert n == n2
    assert np.array_equal(modified, original)

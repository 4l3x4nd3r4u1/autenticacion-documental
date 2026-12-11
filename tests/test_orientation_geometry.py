import cv2 as cv
import numpy as np
from backend.analysis import analyze
from backend.demo import ROOT

def test_rotated_manual_synthetic_reference():
    ref=cv.imread(str(ROOT/'demo.png'))
    img=cv.rotate(ref,cv.ROTATE_90_CLOCKWISE)
    h,w=img.shape[:2]
    result=analyze(img,{'reference':'demo','corners':[[0,0],[w-1,0],[w-1,h-1],[0,h-1]]})
    assert result['score'] is not None
    assert result['registration_error_px']<=3
    assert result['orientation_candidate']!=0
    assert result['status']=='Compatible'

def test_perspective_and_rotation_synthetic_reference():
    img=cv.imread(str(ROOT/'capture30.png'))
    first=analyze(img,{'reference':'demo'})
    second=analyze(cv.rotate(img,cv.ROTATE_90_CLOCKWISE),{'reference':'demo'})
    for result in (first,second):
        assert result['score'] is not None
        assert result['registration_error_px']<=3
        assert result['status']=='Compatible'
    assert abs(first['score']-second['score'])<2

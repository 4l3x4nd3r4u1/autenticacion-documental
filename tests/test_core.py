import json
import cv2 as cv
import numpy as np
from backend.demo import ROOT
from backend.main import analyze
from backend.geometry import area,inside,intersect,quaternion
from backend.forensics import gradients,corr

def test_geometry():
    p=[[0,0],[4,0],[4,3],[0,3]]; assert area(p)==12; assert inside(p,(2,2)); assert not inside(p,(5,2)); assert intersect(p[0],p[2],p[1],p[3]); assert not intersect((0,0),(1,0),(2,0),(3,0))
def test_quaternion(): assert np.allclose(quaternion(np.eye(3)),[0,0,0,1])
def test_gradient():
    a=np.zeros((32,32,3),np.uint8); a[:,16:]=255; assert gradients(a).max()>0; assert corr(a,a)>.99
def test_demo_30():
    img=cv.imread(str(ROOT/'capture30.png')); opts=json.loads((ROOT/'capture30.json').read_text()); r=analyze(img,opts); assert abs(r['pose']['inclinacion_grados']-30)<1; assert r['pose']['error_px']<3; assert r['score'] is not None and 0<=r['score']<=100; assert len(r['regions'])==3; assert len(r['affine'])==2

def test_api():
    from fastapi.testclient import TestClient
    from backend.main import app
    c=TestClient(app); assert c.get('/api/health').status_code==200
    assert c.post('/api/analyze',files={'file':('bad.png',b'bad','image/png')}).status_code==400
    r=c.post('/api/analyze',files={'file':('capture.png',(ROOT/'capture30.png').read_bytes(),'image/png')},data={'options':(ROOT/'capture30.json').read_text()}); assert r.status_code==200; assert r.json()['score'] is not None


def test_photo_like_registration():
    from backend.forensics import register
    ref=cv.imread(str(ROOT/'demo.png'))
    rng=np.random.default_rng(17)
    photo=cv.GaussianBlur(ref,(5,5),1.1).astype(np.float32)
    photo=photo*np.linspace(.65,1.05,ref.shape[1])[None,:,None]+rng.normal(0,3,photo.shape)
    photo=np.clip(photo,0,255).astype(np.uint8)
    report=[]
    _, A, err, n=register(photo,ref,report)
    assert err<=3 and n>=12 and report[-1]['accepted']
    assert np.max(np.abs(A[:,:2]-np.eye(2)))<.05


def test_unrelated_reference_rejected():
    import pytest
    from backend.forensics import register,RegistrationError
    ref=cv.imread(str(ROOT/'demo.png'))
    blank=np.full_like(ref,128)
    with pytest.raises(RegistrationError): register(blank,ref)


def test_catalog():
    from backend.references import catalog,load_reference
    import pytest
    assert catalog()[0]['ready']
    with pytest.raises(ValueError): load_reference('../demo')


def test_photo_with_shadows_and_periodic_noise():
    from backend.forensics import register
    ref=cv.imread(str(ROOT/'demo.png'))
    y,x=np.indices(ref.shape[:2]); rng=np.random.default_rng(9)
    shadow=.72+.20*np.cos(x/190)+.08*np.sin(y/85)
    interference=7*np.sin(x*1.8+y*.4)
    photo=cv.GaussianBlur(ref,(5,5),.9).astype(float)*shadow[:,:,None]+interference[:,:,None]+rng.normal(0,2,ref.shape)
    photo=np.clip(photo,0,255).astype(np.uint8)
    report=[]; _,A,err,n=register(photo,ref,report)
    assert err<=3 and n>=12
    assert np.max(np.abs(A[:,:2]-np.eye(2)))<.05


def test_local_contrast_keeps_original():
    from backend.forensics import local_contrast
    a=cv.imread(str(ROOT/'demo.png')); copy=a.copy(); b=local_contrast(a)
    assert np.array_equal(a,copy) and b.shape==a.shape[:2] and b.dtype==np.uint8

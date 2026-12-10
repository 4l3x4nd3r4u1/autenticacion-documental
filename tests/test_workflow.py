"""Integration checks adapted from Alex's HU01/HU03 and new HU04 tests."""
import json
from pathlib import Path
import cv2 as cv
import numpy as np
import pytest
from fastapi.testclient import TestClient
from backend import main
from backend.demo import ROOT
from backend.storage import Storage
from backend.geometry import window_viewport
from backend.forensics import fixed_region_features


@pytest.fixture
def client(monkeypatch,tmp_path):
    monkeypatch.setattr(main,'store',Storage(tmp_path))
    with TestClient(main.app) as c:
        yield c


def upload(client,name='documento.png',data=None):
    if data is None: data=(ROOT/'capture30.png').read_bytes()
    return client.post('/api/images',files={'image':(name,data,'image/png')})


def test_registration_and_reopen(client,tmp_path,monkeypatch):
    assert client.get('/api/images').json()=={'items':[],'total':0}
    response=upload(client)
    assert response.status_code==201
    item=response.json(); key=item['id']
    assert item['status']=='Pendiente' and item['width']==1100 and item['height']==800
    assert (tmp_path/'uploads'/item['stored_name']).is_file()
    assert json.loads((tmp_path/'metadata'/f'{key}.json').read_text())['id']==key
    monkeypatch.setattr(main,'store',Storage(tmp_path))
    assert client.get('/api/images').json()['items'][0]['id']==key
    assert client.get(item['file_url']).content==(ROOT/'capture30.png').read_bytes()
    assert client.get('/api/analyses').json()['total']==0


@pytest.mark.parametrize('name,data,status',[('doc.pdf',b'text',415),('bad.png',b'text',400),('bad.png',b'\x89PNG\r\n\x1a\ninvalid',400),('large.png',b'X'*(10*1024*1024+1),413)])
def test_upload_rejections(client,name,data,status):
    assert upload(client,name,data).status_code==status
    assert client.get('/api/images').json()['total']==0


def test_small_and_missing_upload(client):
    _,buf=cv.imencode('.png',np.zeros((100,100,3),np.uint8))
    assert upload(client,data=buf.tobytes()).status_code==422
    assert client.post('/api/images').status_code==422


def test_analysis_history_and_export(client,tmp_path,monkeypatch):
    meta=upload(client).json(); key=meta['id']
    opts=json.loads((ROOT/'capture30.json').read_text())
    response=client.post(f'/api/images/{key}/analyze',json=opts)
    assert response.status_code==200
    result=response.json(); aid=result['analysis_id']
    assert result['status']=='Compatible' and result['score']>80
    assert result['pose']['inclinacion_grados']==pytest.approx(30,abs=.001)
    assert result['regions'][-1]['observed_crossings']['detected']
    assert all(r['camera_frustum']['inside_fraction']>.98 for r in result['regions'])
    assert client.get('/api/images').json()['items'][0]['last_analysis_id']==aid
    monkeypatch.setattr(main,'store',Storage(tmp_path))
    assert client.get('/api/analyses').json()['items'][0]['analysis_id']==aid
    assert client.get(f'/api/analyses/{aid}').json()==result
    report=client.get(f'/api/analyses/{aid}/report')
    assert report.json()==result and 'attachment' in report.headers['content-disposition']
    assert report.json()['heatmap'].startswith('data:image/png;base64,')
    assert report.json()['homography'] and report.json()['metrics']


def test_invalid_ids_and_reference(client):
    assert client.get('/api/images/not-an-id/file').status_code==404
    assert client.get('/api/analyses/not-an-id').status_code==404
    key=upload(client).json()['id']
    assert client.post(f'/api/images/{key}/analyze',json={'reference':'unknown'}).status_code==422
    assert client.get('/api/analyses').json()['total']==0


def test_reference_catalog_and_ci(client):
    catalog={r['id']:r for r in client.get('/api/references').json()}
    assert catalog['bolivia-ci-front']['ready'] and not catalog['bol-passport']['ready']
    key=upload(client,data=(ROOT/'bolivia-ci-front.png').read_bytes()).json()['id']
    r=client.post(f'/api/images/{key}/analyze',json={'reference':'bolivia-ci-front'}).json()
    assert r['score']>90 and r['status']=='Compatible'
    assert 0<r['compared_pixels']<800*520
    assert r['pose'] is None and not r['elastic']['applied']
    assert any('experimental' in w for w in r['warnings'])


def test_mask_excludes_variable_fields():
    a=cv.imread(str(ROOT/'bolivia-ci-front.png')); b=a.copy()
    cfg=json.loads((ROOT/'bolivia-ci-front.json').read_text())
    b[100:210,80:450]=0
    heat,metrics,count=fixed_region_features(b,a,cfg['regions'])
    assert metrics['correlacion_cruzada']==pytest.approx(1)
    assert np.count_nonzero(heat)==0
    assert 0<count<a.shape[0]*a.shape[1]


def test_window_viewport():
    A=np.asarray(window_viewport([10,20,110,220],[0,0,1,1]))
    assert np.allclose(A@[10,20,1],[0,0,1])
    assert np.allclose(A@[110,220,1],[1,1,1])


def test_no_document_is_inconclusive(client):
    _,buf=cv.imencode('.png',np.zeros((500,1000,3),np.uint8))
    key=upload(client,data=buf.tobytes()).json()['id']
    r=client.post(f'/api/images/{key}/analyze',json={}).json()
    assert r['status']=='No concluyente' and r['score'] is None and r['warnings']
    assert client.get('/api/analyses').json()['total']==1


def test_elastic_reduces_controlled_deformation():
    from backend.forensics import elastic
    a=cv.imread(str(ROOT/'demo.png')); y,x=np.indices(a.shape[:2],dtype=np.float32)
    b=cv.remap(a,x+2.5*np.sin(y/65),y,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
    _,m=elastic(b,a)
    assert m['applied'] and m['after']<m['before']


def test_local_texture_and_frustum():
    from backend.analysis import analyze
    a=cv.imread(str(ROOT/'capture30.png')); opts=json.loads((ROOT/'capture30.json').read_text())
    r=analyze(a,opts)
    alignment=r['regions'][0]['local_alignment']
    assert alignment['evaluated'] and alignment['correlation']>.8
    assert abs(alignment['rotation_degrees'])<1
    assert all(x['camera_frustum']['inside_fraction']>.98 for x in r['regions'])
    assert r['window_viewport']['capture_dpi'] is None


def test_mismatched_calibration_resolution():
    from backend.analysis import analyze
    a=cv.imread(str(ROOT/'capture30.png')); opts=json.loads((ROOT/'capture30.json').read_text()); opts['calibration_resolution']=[100,100]
    with pytest.raises(ValueError,match='resolución'): analyze(a,opts)

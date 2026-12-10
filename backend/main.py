import json
from pathlib import Path
import cv2 as cv
import numpy as np
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse
from .demo import ROOT
from .references import catalog
app=FastAPI(title='Autenticación documental — prototipo académico')

from .analysis import analyze

@app.get('/api/references')
def references(): return catalog()

@app.get('/api/health')
def health(): return {'status':'ok'}
@app.get('/api/demo/{name}')
def demo(name:str):
    if name not in {'demo.png','capture30.png','capture30.json'}: raise HTTPException(404)
    return FileResponse(ROOT/name)
@app.post('/api/analyze')
def endpoint(file:UploadFile=File(...), options:str=Form('{}')):
    data=file.file.read(10*1024*1024+1)
    if len(data)>10*1024*1024: raise HTTPException(413,'Máximo 10 MB')
    if not (data.startswith(b'\xff\xd8\xff') or data.startswith(b'\x89PNG\r\n\x1a\n')): raise HTTPException(400,'Solo JPG o PNG')
    try:
        img=cv.imdecode(np.frombuffer(data,np.uint8),cv.IMREAD_COLOR)
        if img is None or min(img.shape[:2])<200 or img.shape[0]*img.shape[1]>24000000: raise ValueError('Imagen inválida o resolución fuera de rango')
        return analyze(img,json.loads(options),data.startswith(b'\xff\xd8'))
    except (ValueError,TypeError,KeyError,cv.error) as e: raise HTTPException(422,str(e)) from e

# HU01–HU04: register, consult, analyze and export. Original direct endpoint retained.
from os import environ
from fastapi import Body
from fastapi.responses import JSONResponse
from .storage import Storage

store = Storage(environ.get('DOCUMENT_DATA_DIR', str(ROOT.parent / 'data')))


def decode_upload(data):
    if len(data) > 10*1024*1024:
        raise HTTPException(413, 'Máximo 10 MB')
    jpeg = data.startswith(b'\xff\xd8\xff')
    if not (jpeg or data.startswith(b'\x89PNG\r\n\x1a\n')):
        raise HTTPException(400, 'Solo JPG o PNG válidos')
    img = cv.imdecode(np.frombuffer(data, np.uint8), cv.IMREAD_COLOR)
    if img is None:
        raise HTTPException(400, 'Imagen ilegible')
    if min(img.shape[:2]) < 200 or img.shape[0]*img.shape[1] > 24000000:
        raise HTTPException(422, 'Resolución fuera de rango: mínimo 200 px por lado, máximo 24 MP')
    return img, jpeg


@app.post('/api/images', status_code=201)
def register_image(image: UploadFile = File(...)):
    if Path(image.filename or '').suffix.lower() not in {'.jpg', '.jpeg', '.png'}:
        raise HTTPException(415, 'Solo archivos JPG, JPEG o PNG')
    data = image.file.read(10*1024*1024+1)
    img, jpeg = decode_upload(data)
    return store.add(data, img, image.filename or 'imagen', jpeg)


@app.get('/api/images')
def list_images():
    items = store.list('metadata')
    return {'items': items, 'total': len(items)}


@app.get('/api/images/{image_id}/file')
def image_file(image_id: str):
    return FileResponse(store.image_path(image_id), headers={'Cache-Control': 'no-store'})


@app.post('/api/images/{image_id}/analyze')
def analyze_image(image_id: str, options: dict = Body(default={})):
    data = store.image_path(image_id).read_bytes()
    img, jpeg = decode_upload(data)
    try:
        result = analyze(img, options, jpeg)
    except (ValueError, TypeError, KeyError, cv.error) as exc:
        raise HTTPException(422, str(exc)) from exc
    return store.save_analysis(image_id, result)


@app.get('/api/analyses')
def list_analyses():
    keys = ('analysis_id', 'image_id', 'created_at', 'template', 'score', 'status')
    items = [{k: r.get(k) for k in keys} for r in store.list('analysis')]
    return {'items': items, 'total': len(items)}


@app.get('/api/analyses/{analysis_id}')
def analysis_detail(analysis_id: str):
    return JSONResponse(store.read('analysis', analysis_id), headers={'Cache-Control': 'no-store'})


@app.get('/api/analyses/{analysis_id}/report')
def analysis_report(analysis_id: str):
    return JSONResponse(store.read('analysis', analysis_id), headers={'Content-Disposition': f'attachment; filename="analysis-{analysis_id}.json"', 'Cache-Control': 'no-store'})

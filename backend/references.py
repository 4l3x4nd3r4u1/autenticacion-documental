"""Local reference catalog. Never silently substitute an unrelated document."""
import json
from pathlib import Path
import cv2 as cv
from .demo import ROOT

CATALOG = {
    'demo': {'label': 'Muestra didáctica', 'source': None},
    'bolivia-ci-front': {'label': 'Bolivia — cédula (anverso didáctico)', 'source': 'https://www.segip.gob.bo/'},
    'bol-passport': {'label': 'Bolivia — pasaporte corriente electrónico',
        'source': 'https://ingroupe.com/app/uploads/2022/08/bolivian-electronic-passport-designed-by-in-groupe-1.pdf'},
}


def load_reference(key):
    if not isinstance(key, str) or key not in CATALOG:
        raise ValueError('Tipo de referencia desconocido')
    path = ROOT / (key + '.json')
    image = ROOT / (key + '.png')
    if not path.is_file() or not image.is_file():
        raise ValueError('Referencia pendiente de instalar: se requiere una muestra autorizada de la misma edición.')
    cfg = json.loads(path.read_text(encoding='utf-8'))
    ref = cv.imread(str(image))
    if ref is None or cfg.get('id') != key or ref.shape[:2] != (cfg['height'],cfg['width']):
        raise ValueError('Referencia local inválida')
    for region in cfg['regions']:
        x,y,X,Y=region['box']
        if not (0<=x<X<=cfg['width'] and 0<=y<Y<=cfg['height']):
            raise ValueError('Región de referencia inválida')
    return cfg, ref


def catalog():
    result=[]
    for key, info in CATALOG.items():
        try:
            load_reference(key); ready=True
        except (ValueError, OSError, KeyError, TypeError):
            ready=False
        result.append({'id':key, **info, 'ready':ready})
    return result

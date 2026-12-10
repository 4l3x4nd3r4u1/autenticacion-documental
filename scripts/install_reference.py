"""Install an authorized, already rectified reference image locally, not a document generator."""
import argparse
import hashlib
import json
from pathlib import Path
import cv2 as cv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('--version', required=True, help='Edition identifier, not an assumed issue date')
    parser.add_argument('--source', required=True, help='Provenance of authorized reference')
    parser.add_argument('--authorized', action='store_true', required=True)
    args = parser.parse_args()
    data = args.image.read_bytes()
    img = cv.imread(str(args.image))
    if img is None or min(img.shape[:2])<200 or img.shape[0]*img.shape[1]>24000000:
        parser.error('Imagen inválida o resolución fuera de rango')
    root = Path(__file__).resolve().parents[1]/'templates'
    image, metadata = root/'bol-passport.png', root/'bol-passport.json'
    if image.exists() or metadata.exists():
        parser.error('Ya existe una referencia. Respáldala y retírala antes de instalar otra edición.')
    h,w=img.shape[:2]
    if not cv.imwrite(str(image),img):
        raise RuntimeError('No se pudo guardar la referencia')
    metadata.write_text(json.dumps({'id':'bol-passport','version':args.version,'width':w,'height':h,'dpi':None,'regions':[], 'source':args.source,'original_sha256':hashlib.sha256(data).hexdigest(),'validated':False},ensure_ascii=False,indent=2),encoding='utf-8')
    print('Referencia local instalada. Solo análisis experimental; score y regiones de seguridad pendientes de validación.')

if __name__=='__main__': main()

"""Calculate camera intrinsics from authorized chessboard photographs, not ID images."""
import argparse
import json
from pathlib import Path
import cv2 as cv
import numpy as np


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--cols',type=int,required=True,help='Internal corners horizontally')
    parser.add_argument('--rows',type=int,required=True,help='Internal corners vertically')
    parser.add_argument('--square-mm',type=float,required=True)
    parser.add_argument('--output',type=Path,default=Path('camera.json'))
    args=parser.parse_args()
    if min(args.cols,args.rows)<3 or args.square_mm<=0: parser.error('Tablero inválido')
    obj=np.zeros((args.cols*args.rows,3),np.float32)
    obj[:,:2]=np.mgrid[0:args.cols,0:args.rows].T.reshape(-1,2)*args.square_mm
    objects,points=[],[];size=None
    for p in sorted(args.directory.iterdir()):
        if p.suffix.lower() not in {'.jpg','.jpeg','.png'}:continue
        img=cv.imread(str(p),cv.IMREAD_GRAYSCALE)
        if img is None:continue
        shape=img.shape[::-1]
        if size and size!=shape:raise ValueError('Usa una única resolución y orientación')
        size=shape
        ok,corners=cv.findChessboardCornersSB(img,(args.cols,args.rows))
        if ok:objects.append(obj.copy());points.append(corners.astype(np.float32))
    if len(points)<10:parser.error('Se requieren al menos diez vistas del tablero detectadas')
    rms,K,dist,_,_=cv.calibrateCamera(objects,points,size,None,None)
    args.output.write_text(json.dumps({'camera_matrix':K.tolist(),'distortion':dist.ravel().tolist(),'calibration_resolution':list(size),'rms_px':rms,'views':len(points)},indent=2))
    print(f'Calibración guardada en {args.output}; RMS {rms:.3f} px; {len(points)} vistas. Valida con fotografías independientes.')

if __name__=='__main__':main()

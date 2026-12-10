"""Synthetic educational specimen, not an official document."""
from pathlib import Path
import cv2 as cv
import numpy as np
import json
ROOT=Path(__file__).resolve().parents[1]/'templates'
def generate():
    ROOT.mkdir(exist_ok=True); w,h=800,560; a=np.full((h,w,3),(235,241,245),np.uint8)
    cv.rectangle(a,(3,3),(796,556),(45,60,70),5)
    cv.putText(a,'MUESTRA DIDACTICA - NO VALIDA',(22,55),cv.FONT_HERSHEY_SIMPLEX,.9,(20,30,160),2)
    rng=np.random.default_rng(42)
    for i in range(24):
        x=np.arange(30,770); y=200+i*4+8*np.sin(x/19+i*.3); cv.polylines(a,[np.int32(np.c_[x,y])],False,(150,175,160),1)
    for i in range(70):
        x,y=rng.integers([35,85],[765,525]); cv.circle(a,(int(x),int(y)),int(rng.integers(2,6)),(90,120,160),1)
    for y in range(90,185,28): cv.putText(a,'DATOS FICTICIOS / TEST',(240,y),cv.FONT_HERSHEY_SIMPLEX,.62,(40,50,60),1)
    cv.rectangle(a,(35,80),(195,185),(80,100,120),2); cv.circle(a,(115,116),24,(130,140,150),-1); cv.ellipse(a,(115,174),(48,30),0,180,360,(130,140,150),-1)
    cv.rectangle(a,(510,330),(750,490),(60,100,160),2); cv.line(a,(530,350),(730,470),(60,100,160),3); cv.line(a,(730,350),(530,470),(60,100,160),3)
    for y in range(345,490,15): cv.putText(a,'MICRO TEST 012345',(35,y),cv.FONT_HERSHEY_SIMPLEX,.32,(50,70,80),1)
    cv.putText(a,'SIN VALIDEZ LEGAL',(35,530),cv.FONT_HERSHEY_SIMPLEX,.8,(20,30,160),2)
    cv.imwrite(str(ROOT/'demo.png'),a)
    (ROOT/'demo.json').write_text(json.dumps({'id':'demo','version':'1.0','width':w,'height':h,'dpi':200,'regions':[{'name':'Patron ondulado','box':[30,190,770,305]},{'name':'Microtexto simulado','box':[35,330,240,490]},{'name':'Patron cruzado simulado','box':[510,330,750,490]}]},indent=2))
    K=np.array([[1100.,0,550],[0,1100,400],[0,0,1]])
    obj=np.float32([[0,0,0],[799,0,0],[799,559,0],[0,559,0]])
    p=cv.projectPoints(obj,np.array([np.pi/6,0,0]),np.array([-400.,-280,1250]),K,None)[0].reshape(-1,2)
    H=cv.getPerspectiveTransform(obj[:,:2].copy(),p); image=cv.warpPerspective(a,H,(1100,800),borderValue=(35,35,35)); cv.imwrite(str(ROOT/'capture30.png'),image)
    (ROOT/'capture30.json').write_text(json.dumps({'corners':p.tolist(),'camera_matrix':K.tolist(),'distortion':[0,0,0,0,0]},indent=2))
if __name__=='__main__': generate()

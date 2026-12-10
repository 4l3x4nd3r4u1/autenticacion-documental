"""Transformaciones y geometría; coordenadas de imagen (x,y)."""
import cv2 as cv
import numpy as np

def order_quad(p):
    p=np.asarray(p,np.float32).reshape(4,2)
    c=p.mean(0); p=p[np.argsort(np.arctan2(p[:,1]-c[1],p[:,0]-c[0]))]
    p=np.roll(p,-np.argmin(p.sum(1)),axis=0)
    if not cv.isContourConvex(p) or abs(cv.contourArea(p))<100: raise ValueError('Cuadrilátero inválido')
    return p

def corners(img):
    g=cv.cvtColor(img,cv.COLOR_BGR2GRAY); e=cv.Canny(cv.GaussianBlur(g,(5,5),0),50,150)
    cs,_=cv.findContours(e,cv.RETR_LIST,cv.CHAIN_APPROX_SIMPLE)
    for c in sorted(cs,key=cv.contourArea,reverse=True):
        p=cv.approxPolyDP(c,.02*cv.arcLength(c,True),True)
        if len(p)==4 and cv.isContourConvex(p) and cv.contourArea(p)>.15*g.size: return order_quad(p)
    raise ValueError('No se detectaron cuatro esquinas. Selecciónalas manualmente.')

def rectify(img,p,w,h):
    dst=np.float32([[0,0],[w-1,0],[w-1,h-1],[0,h-1]])
    H=cv.getPerspectiveTransform(p,dst)
    return cv.warpPerspective(img,H,(w,h)),H,dst

def quaternion(R):
    # Stable eigenvector formulation, returns x,y,z,w.
    r=R; K=np.array([[r[0,0]-r[1,1]-r[2,2],r[1,0]+r[0,1],r[2,0]+r[0,2],r[2,1]-r[1,2]], [r[1,0]+r[0,1],r[1,1]-r[0,0]-r[2,2],r[2,1]+r[1,2],r[0,2]-r[2,0]], [r[2,0]+r[0,2],r[2,1]+r[1,2],r[2,2]-r[0,0]-r[1,1],r[1,0]-r[0,1]], [r[2,1]-r[1,2],r[0,2]-r[2,0],r[1,0]-r[0,1],np.trace(r)]])/3
    q=np.linalg.eigh(K)[1][:,-1]; return q if q[3]>=0 else -q

def pose(p,K,w,h):
    obj=np.float32([[0,0,0],[w-1,0,0],[w-1,h-1,0],[0,h-1,0]])
    ok,r,t=cv.solvePnP(obj,p,K,None,flags=cv.SOLVEPNP_ITERATIVE)
    if not ok: raise ValueError('Pose no resuelta')
    R=cv.Rodrigues(r)[0]; proj=cv.projectPoints(obj,r,t,K,None)[0].reshape(-1,2)
    return {'quaternion_xyzw':quaternion(R).tolist(),'inclinacion_grados':float(np.degrees(np.arccos(np.clip(R[2,2],-1,1)))),'error_px':float(np.sqrt(np.mean(np.sum((proj-p)**2,axis=1)))), 'rotation_matrix':R.tolist(), 'translation':t.ravel().tolist()}

def area(p):
    p=np.asarray(p); return float(abs(np.dot(p[:,0],np.roll(p[:,1],-1))-np.dot(p[:,1],np.roll(p[:,0],-1)))/2)

def inside(p,q): return cv.pointPolygonTest(np.float32(p),tuple(map(float,q)),False)>=0

def intersect(a,b,c,d):
    def cross(a,b,c): return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def on(a,b,c): return abs(cross(a,b,c))<1e-8 and all(min(a[i],b[i])-1e-8<=c[i]<=max(a[i],b[i])+1e-8 for i in range(2))
    x,y,z,w=cross(a,b,c),cross(a,b,d),cross(c,d,a),cross(c,d,b)
    return (x*y<0 and z*w<0) or on(a,b,c) or on(a,b,d) or on(c,d,a) or on(c,d,b)


def window_viewport(window, viewport):
    """Map source rectangle to destination rectangle in homogeneous coordinates."""
    x,y,X,Y = map(float,window)
    u,v,U,V = map(float,viewport)
    if X<=x or Y<=y or U<=u or V<=v:
        raise ValueError('Dimensiones window-viewport inválidas')
    sx,sy=(U-u)/(X-x),(V-v)/(Y-y)
    return [[sx,0,u-sx*x],[0,sy,v-sy*y],[0,0,1]]


def frustum_region(poly, pose_data, K, image_shape, affine):
    """Project a reference polygon into a calibrated camera and clip to its image frustum.

    The planar object coordinate system is the rectified document, in reference-pixel units.
    This is geometric visibility, not physical occlusion or hologram verification.
    """
    if pose_data is None or K is None:
        return {'evaluated':False,'reason':'Requiere calibración de cámara'}
    plane=cv.transform(np.float32(poly)[None],cv.invertAffineTransform(affine))[0]
    xyz=np.c_[plane,np.zeros(len(plane))]
    R=np.asarray(pose_data['rotation_matrix']); t=np.asarray(pose_data['translation'])
    camera=xyz@R.T+t
    if np.any(camera[:,2]<=0):
        return {'evaluated':True,'inside_fraction':None,'reason':'Región cruza o queda detrás del plano de cámara'}
    pr=camera@K.T
    uv=np.float32(pr[:,:2]/pr[:,2,None]); ih,iw=image_shape[:2]
    bounds=np.float32([[0,0],[iw-1,0],[iw-1,ih-1],[0,ih-1]])
    projected_area=abs(cv.contourArea(uv))
    visible,_=cv.intersectConvexConvex(uv,bounds)
    return {'evaluated':True,'inside_fraction':float(np.clip(visible/max(projected_area,1e-6),0,1)), 'culled':visible<=0}

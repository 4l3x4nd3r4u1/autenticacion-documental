import cv2 as cv
import numpy as np

def gray(a): return cv.cvtColor(a,cv.COLOR_BGR2GRAY)
def normalize(a): return cv.createCLAHE(2,(8,8)).apply(gray(a))
def gradients(a):
    g=gray(a); x=cv.Sobel(g,cv.CV_32F,1,0); y=cv.Sobel(g,cv.CV_32F,0,1); return cv.magnitude(x,y)
def corr(a,b):
    a=a.astype(float).ravel(); b=b.astype(float).ravel(); a-=a.mean(); b-=b.mean(); n=np.linalg.norm(a)*np.linalg.norm(b)
    return float(np.clip(np.dot(a,b)/n,-1,1)) if n>1e-9 else None

class RegistrationError(ValueError):
    def __init__(self, diagnostics):
        super().__init__('Registro afín no confiable: revisa nitidez, reflejos y esquinas.')
        self.diagnostics = diagnostics


def local_contrast(a, sigma=9):
    """Suppress slowly varying illumination on a registration-only copy."""
    g = gray(a).astype(np.float32)
    base = cv.GaussianBlur(g, (0, 0), sigma)
    residual = g - base
    spread = np.sqrt(cv.GaussianBlur(residual ** 2, (0, 0), sigma))
    return np.uint8(np.clip(128 + 35 * residual / np.maximum(spread, 5), 0, 255))


def register(a, b, diagnostics=None, reference_mask=None, geometry_check=None):
    """Match independent features; preserve original pixels for forensic analysis."""
    report = diagnostics if diagnostics is not None else []
    fallback = None
    # Both inputs must exclude variable fields before any preprocessing.
    # Work on copies; the original evidence and score remain unchanged.
    if reference_mask is not None:
        allowed = reference_mask > 0
        if allowed.shape != a.shape[:2] or allowed.shape != b.shape[:2]:
            raise ValueError('Máscara de registro incompatible')
        a_work = np.where(allowed[:, :, None], a, 127).astype(np.uint8)
        b_work = np.where(allowed[:, :, None], b, 127).astype(np.uint8)
        feature_mask = cv.erode(reference_mask, np.ones((7, 7), np.uint8))
    else:
        a_work, b_work, feature_mask = a, b, None
    for method in ('ORB', 'ORB-CLAHE', 'SIFT-CLAHE', 'SIFT-LOCAL', 'SIFT-LOCAL-SMOOTH'):
        if method == 'ORB':
            x, y = gray(a_work), gray(b_work)
        elif 'LOCAL' in method:
            x, y = local_contrast(a_work), local_contrast(b_work)
            if method.endswith('SMOOTH'):
                x, y = cv.GaussianBlur(x, (5, 5), 1.2), cv.GaussianBlur(y, (5, 5), 1.2)
        else:
            x = cv.GaussianBlur(normalize(a_work), (3, 3), 0)
            y = cv.GaussianBlur(normalize(b_work), (3, 3), 0)
        detector = cv.SIFT_create(nfeatures=2500) if method.startswith('SIFT') else cv.ORB_create(2500)
        norm = cv.NORM_L2 if method.startswith('SIFT') else cv.NORM_HAMMING
        k, d = detector.detectAndCompute(x, feature_mask)
        l, e = detector.detectAndCompute(y, feature_mask)
        item = {'method': method, 'capture_features': len(k), 'reference_features': len(l)}
        report.append(item)
        if d is None or e is None or len(e)<2:
            item['reason'] = 'Características insuficientes'; continue
        pairs = cv.BFMatcher(norm).knnMatch(d, e, k=2)
        good = [m for pair in pairs if len(pair)==2 for m,n in [pair] if m.distance<.75*n.distance]
        # A reference feature must not count multiple times.
        unique = {}
        for m in sorted(good, key=lambda m:m.distance):
            unique.setdefault(m.trainIdx, m)
        good = list(unique.values()); item['matches'] = len(good)
        if len(good)<12:
            item['reason'] = 'Correspondencias insuficientes'; continue
        p = np.float32([k[m.queryIdx].pt for m in good]); q = np.float32([l[m.trainIdx].pt for m in good])
        A, mask = cv.estimateAffine2D(p,q,method=cv.RANSAC,ransacReprojThreshold=3)
        if A is None or mask is None:
            item['reason'] = 'No se pudo estimar matriz'; continue
        idx = mask.ravel().astype(bool); count = int(idx.sum())
        item['inliers'] = count
        if count<12:
            item['reason'] = 'Inliers insuficientes'; continue
        error = float(np.sqrt(np.mean(np.sum((cv.transform(p[None],A)[0][idx]-q[idx])**2,axis=1))))
        spread = float(cv.contourArea(cv.convexHull(q[idx]))/(b.shape[0]*b.shape[1]))
        scales = np.linalg.svd(A[:,:2],compute_uv=False)
        item.update(error_px=error, spatial_coverage=spread, inlier_ratio=count/len(good), scales=scales.tolist())
        if error>3 or spread<.03 or count/len(good)<.25 or np.linalg.det(A[:,:2])<=0 or min(scales)<.7 or max(scales)>1.3:
            item['reason'] = 'Geometría o distribución de correspondencias no confiable'; continue
        item['accepted'] = True
        result = (cv.warpAffine(a,A,(b.shape[1],b.shape[0])), A, error, count)
        if geometry_check is None:
            return result
        item['geometry_complete'] = bool(geometry_check(A))
        if item['geometry_complete']:
            return result
        if fallback is None:
            fallback = result
    if fallback is not None:
        return fallback
    raise RegistrationError(report)

def elastic(a,b):
    # Reference-to-capture flow; capped correction to avoid hiding large changes.
    flow=cv.calcOpticalFlowFarneback(gray(b),gray(a),None,.5,3,21,3,5,1.2,0)
    flow=cv.GaussianBlur(flow,(31,31),0); flow=np.clip(flow,-4,4)
    y,x=np.indices(a.shape[:2],dtype=np.float32); corrected=cv.remap(a,x+flow[:,:,0],y+flow[:,:,1],cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
    err=lambda z:float(np.mean(cv.absdiff(gray(z),gray(b))))
    before,after=err(a),err(corrected)
    return corrected if after<before else a,{'before':before,'after':after,'applied':after<before,'max_displacement_px':float(np.max(np.linalg.norm(flow,axis=2)))}

def features(a,b):
    g,h=normalize(a),normalize(b); delta=cv.absdiff(g,h).astype(np.float32)/255
    ga,gb=gradients(a),gradients(b)
    # Local singular spectrum on small downsampled patches.
    sv=np.zeros(g.shape,np.float32)
    for y in range(0,g.shape[0],64):
        for x in range(0,g.shape[1],64):
            sl=np.s_[y:y+64,x:x+64]; u=np.linalg.svd(cv.resize(g[sl],(16,16)).astype(float),compute_uv=False); v=np.linalg.svd(cv.resize(h[sl],(16,16)).astype(float),compute_uv=False); sv[sl]=min(1,np.linalg.norm(u-v)/(np.linalg.norm(v)+1e-6))
    c=corr(g,h); channels=[corr(a[:,:,i],a[:,:,j]) for i,j in [(0,1),(0,2),(1,2)]]; ref=[corr(b[:,:,i],b[:,:,j]) for i,j in [(0,1),(0,2),(1,2)]]
    valid=[abs(x-y)/2 for x,y in zip(channels,ref) if x is not None and y is not None]
    heat=np.clip(.75*delta+.25*sv,0,1)
    return heat,{'correlacion_cruzada':c,'gradientes':corr(ga,gb),'svd_similitud':float(1-sv.mean()),'intercanal_similitud':float(1-np.mean(valid)) if valid else None}

def jpeg_blocks(a):
    g=gray(a).astype(float); dx=np.abs(np.diff(g,axis=1)); dy=np.abs(np.diff(g,axis=0)); boundary=np.r_[dx[:,7::8].ravel(),dy[7::8,:].ravel()]; interior=np.r_[dx[:,3::8].ravel(),dy[3::8,:].ravel()]; return float(boundary.mean()/(interior.mean()+1e-6))


def fixed_region_features(a, b, regions):
    """Compare only configured rectangles; leave all other pixels out of the score."""
    heat = np.zeros(a.shape[:2], np.float32)
    sums, counts = {}, {}
    total = 0
    for region in regions:
        x,y,X,Y = region['box']
        patch, metrics = features(a[y:Y,x:X], b[y:Y,x:X])
        heat[y:Y,x:X] = np.maximum(heat[y:Y,x:X], patch)
        n = (X-x)*(Y-y)
        total += n
        for key, value in metrics.items():
            if value is not None:
                sums[key] = sums.get(key, 0) + n*value
                counts[key] = counts.get(key, 0) + n
    keys = ('correlacion_cruzada','gradientes','svd_similitud','intercanal_similitud')
    return heat, {k: sums[k]/counts[k] if counts.get(k) else None for k in keys}, total


def local_alignment(a, b):
    """Diagnostic affine registration of a local texture; does not alter the evidence."""
    x,y=normalize(a),normalize(b)
    warp=np.eye(2,3,dtype=np.float32)
    try:
        coefficient,warp=cv.findTransformECC(y,x,warp,cv.MOTION_AFFINE,(cv.TERM_CRITERIA_EPS|cv.TERM_CRITERIA_COUNT,45,1e-5),None,5)
    except cv.error:
        return {'evaluated':False,'reason':'Textura insuficiente o registro local sin convergencia'}
    u,s,v=np.linalg.svd(warp[:,:2]); R=u@v
    if np.linalg.det(R)<=0 or min(s)<.8 or max(s)>1.2 or coefficient<.4:
        return {'evaluated':False,'reason':'Transformación local no confiable'}
    return {'evaluated':True,'correlation':float(coefficient),'rotation_degrees':float(np.degrees(np.arctan2(R[1,0],R[0,0]))),'rotation_matrix':R.tolist(),'scale':s.tolist(),'matrix_reference_to_capture':warp.tolist()}


def observed_crossings(a):
    """Detect intersecting line segments in the fictional crossed-pattern sample."""
    from .geometry import intersect
    edges=cv.Canny(gray(a),40,120)
    lines=cv.HoughLinesP(edges,1,np.pi/180,35,minLineLength=35,maxLineGap=8)
    segments=[] if lines is None else [tuple(map(int,l[0])) for l in lines]
    # Compare only non-axis-aligned segments, excluding rectangular frame edges.
    segments=[s for s in segments if abs(s[2]-s[0])>12 and abs(s[3]-s[1])>12][:80]
    crossings=0
    for i,(x,y,X,Y) in enumerate(segments):
        for u,v,U,V in segments[i+1:]:
            d=np.array([X-x,Y-y]); e=np.array([U-u,V-v]); sine=abs(float(d[0]*e[1]-d[1]*e[0]))/max(np.linalg.norm(d)*np.linalg.norm(e),1)
            if sine>.3 and intersect((x,y),(X,Y),(u,v),(U,V)): crossings+=1
    return {'segments_detected':len(segments),'intersecting_pairs':crossings,'detected':crossings>0,'scope':'Patrón cruzado ficticio; no verifica hologramas físicos'}

"""Mathematical analysis service. It never persists photographs by itself."""
import base64
import time
import cv2 as cv
import numpy as np
from . import geometry as g, forensics as f
from .references import load_reference

def encode(a):
    ok,b=cv.imencode('.png',a)
    if not ok: raise ValueError('Error de codificación')
    return 'data:image/png;base64,'+base64.b64encode(b).decode()

def analyze(img, options, is_jpeg=False):
    start=time.perf_counter(); cfg,ref=load_reference(options.get('reference','demo')); w,h=cfg['width'],cfg['height']; original=img.copy()
    K=None; distortion=None
    if options.get('camera_matrix') is not None:
        K=np.asarray(options['camera_matrix'],float); distortion=np.asarray(options.get('distortion',[0]*5),float)
        if K.shape!=(3,3) or not np.isfinite(K).all() or min(K[0,0],K[1,1])<=0 or distortion.size not in (4,5,8,12,14) or not np.isfinite(distortion).all(): raise ValueError('Calibración inválida')
        if options.get('calibration_resolution') is not None and list(options['calibration_resolution'])!=[img.shape[1],img.shape[0]]:
            raise ValueError('La resolución no coincide con la calibración de cámara')
        img=cv.undistort(img,K,distortion)
    detection_method='manual' if options.get('corners') is not None else 'contour'
    if options.get('corners') is not None:
        p=g.order_quad(options['corners'])
    else:
        try: p=g.corners(img)
        except ValueError:
            ih,iw=img.shape[:2]
            if abs((iw/ih)/(w/h)-1)>.08:
                return {'template':cfg['id']+'@'+cfg['version'],'tensor_rgb':list(original.shape),'score':None,'status':'No concluyente','coverage':0,'warnings':['No se detectaron cuatro esquinas. Marca las esquinas manualmente o repite la captura.'],'elapsed_ms':round((time.perf_counter()-start)*1000)}
            detection_method='image_bounds'
            p=np.float32([[0,0],[iw-1,0],[iw-1,ih-1],[0,ih-1]])

    if K is not None and options.get('corners') is not None: p=cv.undistortPoints(p[:,None],K,distortion,P=K).reshape(4,2)
    if np.any(p<0) or np.any(p[:,0]>=img.shape[1]) or np.any(p[:,1]>=img.shape[0]): raise ValueError('Esquinas fuera de imagen')
    rect,H,dst=g.rectify(img,p,w,h); rgb=cv.cvtColor(original,cv.COLOR_BGR2RGB); grad=f.gradients(rect)
    out={'template':cfg['id']+'@'+cfg['version'],'tensor_rgb':list(rgb.shape),'corners':p.tolist(),'canonical':dst.tolist(),'homography':H.tolist(),'rectified':encode(rect),'gradient':encode(cv.normalize(grad,None,0,255,cv.NORM_MINMAX).astype(np.uint8)), 'lens_status':'calibrada según parámetros aportados' if K is not None else 'no evaluada: requiere calibración','pose':g.pose(p,K,w,h) if K is not None else None,'dpi_reference':cfg['dpi'],'jpeg_ratio':f.jpeg_blocks(original) if is_jpeg else None,'score':None,'status':'No concluyente','coverage':0,'warnings':['Referencia sintética, no oficial. El score no acredita autenticidad legal.' if cfg['id']=='demo' else 'Referencia visual experimental. No acredita autenticidad legal ni vigencia.','Hologramas físicos e IR no verificables con esta captura.']}
    out['registration_diagnostics']=[]
    out['detection_method']=detection_method
    out['window_viewport']={'canonical_size_px':[w,h],'unit_viewport_transform':g.window_viewport([0,0,w-1,h-1],[0,0,1,1]),'reference_dpi':cfg.get('dpi'),'capture_dpi':None,'note':'Normalización en píxeles; DPI físico de fotografía no medido'}
    out['capture_quality']={'laplacian_variance':float(cv.Laplacian(f.gray(rect),cv.CV_64F).var()),'mean_brightness':float(f.gray(rect).mean()), 'dark_fraction':float(np.mean(f.gray(rect)<25)), 'bright_fraction':float(np.mean(f.gray(rect)>245))}
    reference_mask=None
    if cfg['id']!='demo' and cfg['regions']:
        reference_mask=np.zeros((h,w),np.uint8)
        for r in cfg['regions']:
            x,y,X,Y=r['box']; reference_mask[y:Y,x:X]=255
    candidates=[p]
    # A calibrated manual pose has a specified coordinate convention.
    if K is None or options.get('corners') is None:
        candidates.extend(np.roll(p,-i,axis=0) for i in (2,1,3))
    if options.get('corners') is None:
        ih,iw=img.shape[:2]
        if abs((iw/ih)/(w/h)-1)<.08:
            candidates.append(np.float32([[0,0],[iw-1,0],[iw-1,ih-1],[0,ih-1]]))
    best=None
    out['orientation_diagnostics']=[]
    for index,candidate in enumerate(candidates):
        rect,H,dst=g.rectify(img,candidate,w,h)
        diagnostics=[]
        initial_valid=cv.warpPerspective(np.full(img.shape[:2],255,np.uint8),H,(w,h))
        def geometry_complete(A):
            valid=cv.warpAffine(initial_valid,A,(w,h))
            return all(float(np.mean(valid[y:Y,x:X]>250))>=.98 for x,y,X,Y in (r['box'] for r in cfg['regions']))
        try:
            aligned,A,error,n=f.register(rect,ref,diagnostics,reference_mask,geometry_check=geometry_complete)
        except f.RegistrationError:
            out['orientation_diagnostics'].append({'candidate':index,'accepted':False})
            continue
        valid=cv.warpPerspective(np.full(img.shape[:2],255,np.uint8),H,(w,h))
        valid=cv.warpAffine(valid,A,(w,h))
        visibility=[float(np.mean(valid[y:Y,x:X]>250)) for x,y,X,Y in (r['box'] for r in cfg['regions'])]
        # Rank by geometric validity, then by residual deformation and support.
        # Never select by final forensic similarity or change score thresholds.
        deformation=float(np.linalg.norm(A[:,:2]-np.eye(2)))
        quality=(all(v>=.98 for v in visibility),-deformation,n,-error)
        out['orientation_diagnostics'].append({'candidate':index,'accepted':True,'min_visibility':min(visibility,default=1.0),'deformation':deformation,'inliers':n,'error_px':error})
        if best is None or quality>best[0]:
            best=(quality,index,candidate,rect,H,aligned,A,error,n,diagnostics)
    if best is None:
        out['warnings'].append('Registro afín no confiable. Prueba con la muestra impresa, luz uniforme y las cuatro esquinas completas.'); out['elapsed_ms']=round((time.perf_counter()-start)*1000); return out
    _,index,p,rect,H,aligned,A,error,n,diagnostics=best
    out['registration_diagnostics']=diagnostics
    out['orientation_candidate']=index
    if index==4: out['detection_method']='image_bounds'
    if out['detection_method']=='image_bounds':
        out['warnings'].append('Se usaron los límites de la fotografía. Si el documento tiene fondo o perspectiva, marca sus cuatro esquinas reales y repite el análisis.')
    out.update(corners=p.tolist(),homography=H.tolist(),rectified=encode(rect),gradient=encode(cv.normalize(f.gradients(rect),None,0,255,cv.NORM_MINMAX).astype(np.uint8)))
    if K is not None: out['pose']=g.pose(p,K,w,h)
    U,s,V=np.linalg.svd(A[:,:2]); R=U@V
    out.update(affine=A.tolist(),rotation=R.tolist(),scale=s.tolist(),registration_error_px=error,inliers=n,aligned=encode(aligned))
    corrected,elastic=f.elastic(aligned,ref) if cfg['id']=='demo' else (aligned,{'applied':False,'reason':'Corrección elástica global desactivada para referencias con campos variables'})
    out['elastic']=elastic
    # Analyze original aligned image to avoid suppressing anomalies by deformation.
    if cfg['id']=='demo':
        heat,metrics=f.features(aligned,ref)
    else:
        heat,metrics,count=f.fixed_region_features(aligned,ref,cfg['regions']); out['compared_pixels']=count
    out['metrics']=metrics; out['warnings'].append('La similitud puede disminuir por reflejos, desenfoque o efecto moiré. No implica falsificación.') if cfg['id']=='demo' and (metrics.get('correlacion_cruzada') or 0)<.65 else None
    mask=cv.warpPerspective(np.full(img.shape[:2],255,np.uint8),H,(w,h)); mask=cv.warpAffine(mask,A,(w,h)); regions=[]
    for region in cfg['regions']:
        x,y,X,Y=region['box']; poly=[[x,y],[X,y],[X,Y],[x,Y]]; visible=float(np.mean(mask[y:Y,x:X]>250)); similarity=f.corr(f.gradients(aligned[y:Y,x:X]),f.gradients(ref[y:Y,x:X])); regions.append({'name':region['name'],'box':region['box'],'area_px2':g.area(poly),'center_inside':g.inside(poly,((x+X)/2,(y+Y)/2)),'diagonals_intersect':g.intersect(poly[0],poly[2],poly[1],poly[3]),'visible_fraction':visible,'clipped':visible<.98,'texture_correlation':similarity})
        regions[-1]['camera_frustum']=g.frustum_region(poly,out['pose'],K,img.shape,A)
        if cfg['id']=='demo' and region['name']=='Patron ondulado':
            regions[-1]['local_alignment']=f.local_alignment(aligned[y:Y,x:X],ref[y:Y,x:X])
        if cfg['id']=='demo' and region['name']=='Patron cruzado simulado':
            regions[-1]['observed_crossings']=f.observed_crossings(aligned[y:Y,x:X])
    out['regions']=regions; out['corrected']=encode(corrected)
    if any(r['clipped'] for r in regions):
        out['warnings'].append('Registro incompleto: hay regiones fuera del área válida. Revisa la captura y la referencia.')
    out['region_visibility']=float(np.mean([r['visible_fraction'] for r in regions])) if regions else None
    weights={'correlacion_cruzada':.35,'gradientes':.25,'svd_similitud':.25,'intercanal_similitud':.15}; available={k:max(0,min(1,v)) for k,v in metrics.items() if v is not None}; coverage=sum(weights[k] for k in available); out['coverage']=coverage; out['weights']=weights
    # Diagnostic only: never substitute for a validated score or classification.
    if cfg['id'] in ('demo','bolivia-ci-front') and regions and coverage>=.75 and coverage>0:
        out['preliminary_score']=round(100*sum(weights[k]*v for k,v in available.items())/coverage,2)
    if cfg['id'] in ('demo','bolivia-ci-front') and regions and coverage>=.75 and all(not r['clipped'] for r in regions) and error<=3 and n>=12:
        out['score']=round(100*sum(weights[k]*v for k,v in available.items())/coverage,2)
        c=metrics.get('correlacion_cruzada'); grad=metrics.get('gradientes')
        if c is not None and grad is not None and c>=.75 and grad>=.70 and out['score']>=80:
            out['status']='Compatible'
        elif c is not None and c<.35 and out['score']<60:
            out['status']='Posiblemente diferente'
        out['warnings'].append('Clasificación experimental: umbrales pendientes de calibración con muestras independientes.')
        if out['status']=='No concluyente': out['warnings'].append('Similitud insuficiente para una clasificación confiable; revisa la captura.')
    else: out['warnings'].append('Evidencia insuficiente para emitir score.' if cfg['id']!='bol-passport' else 'Pasaporte: puntuación suspendida hasta contar con regiones y muestras de validación.')
    if out['score'] is not None:
        out.pop('preliminary_score',None)
    if out['score'] is None and out.get('preliminary_score') is not None:
        out['warnings'].append('Similitud preliminar no validada: puede incluir regiones recortadas. No permite concluir autenticidad.')
    overlay=cv.addWeighted(aligned,.65,cv.applyColorMap(np.uint8(heat*255),cv.COLORMAP_JET),.35,0)
    if cfg['id']!='demo':
        overlay=aligned.copy() if reference_mask is None else np.where(reference_mask[:,:,None]>0,overlay,aligned)
    out['heatmap']=encode(overlay); out['elapsed_ms']=round((time.perf_counter()-start)*1000); return out


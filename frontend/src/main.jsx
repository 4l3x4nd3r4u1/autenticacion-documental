import React,{useState,useRef,useEffect} from 'react';import{createRoot}from'react-dom/client';import './style.css';
function Canvas({src,points=[],onPoint,regions=[]}) {
  const ref=useRef(null), image=useRef(null);
  useEffect(()=>{
    if(!src) return;
    const c=ref.current, img=new Image(); image.current=null;
    function draw(){
      if(!img.naturalWidth||!c) return;
      const d=window.devicePixelRatio||1,w=c.clientWidth||600,h=w*img.naturalHeight/img.naturalWidth;
      c.style.height=h+'px'; c.width=Math.round(w*d); c.height=Math.round(h*d);
      const ctx=c.getContext('2d'); ctx.setTransform(c.width/img.naturalWidth,0,0,c.height/img.naturalHeight,0,0);
      ctx.drawImage(img,0,0);ctx.strokeStyle='#00e5ae';ctx.fillStyle='#00e5ae';ctx.lineWidth=3*img.naturalWidth/w;
      for(const [x,y] of points){ctx.beginPath();ctx.arc(x,y,5*img.naturalWidth/w,0,Math.PI*2);ctx.fill()}
      for(const r of regions){const[x,y,X,Y]=r.box;ctx.strokeRect(x,y,X-x,Y-y)}
    }
    img.onload=()=>{image.current=img;draw()};img.src=src;
    const observer=new ResizeObserver(()=>{if(image.current===img) draw()}); if(c) observer.observe(c);
    return()=>{observer.disconnect();img.onload=null;if(image.current===img)image.current=null;};
  },[src,points,regions]);
  return <canvas ref={ref} aria-label="Imagen y coordenadas del documento" onClick={e=>{
    if(!onPoint||!image.current)return;
    const c=e.currentTarget,r=c.getBoundingClientRect();
    onPoint([(e.clientX-r.left)*image.current.naturalWidth/r.width,(e.clientY-r.top)*image.current.naturalHeight/r.height]);
  }}/>;
}
function Steps({file,busy,result}){return <nav className="steps" aria-label="Estado del análisis">{['Captura','Procesamiento','Resultados'].map((label,i)=><span key={label} className={'step '+(result?'done':busy?(i===0?'done':i===1?'active':''):i===0?'active':'')}>{String(i+1).padStart(2,'0')} · {label}</span>)}</nav>}
const metricNames={correlacion_cruzada:'Correlación cruzada',gradientes:'Gradientes',svd_similitud:'Similitud SVD',intercanal_similitud:'Correlación intercanal'};
function ResultMetrics({result}){return <div className="metrics">{Object.entries(result.metrics||{}).filter(([,v])=>typeof v==='number').map(([k,v])=><div className="metric" key={k}><span>{metricNames[k]||k}</span><b>{(v*100).toFixed(1)}%</b><div className="meter"><i style={{width:Math.max(0,Math.min(100,v*100))+'%'}}/></div></div>)}</div>}

const views = [ ['home','Inicio'], ['register','Registrar fotografía'], ['gallery','Documentos registrados'], ['analysis','Analizar documento'], ['history','Historial'], ['references','Referencias'] ];
async function api(path, options) {
  const res=await fetch(path,options);
  const body=await res.json();
  if(!res.ok) throw new Error(typeof body.detail==='string'?body.detail:JSON.stringify(body.detail||body));
  return body;
}
function Gallery({items,onView,onAnalyze,busy}) {
  if(!items.length) return <p>No hay fotografías registradas todavía.</p>;
  return <div className="grid">{items.map(item=><article key={item.id}>
    <img className="thumbnail" src={item.file_url} alt="Fotografía registrada" loading="lazy"/>
    <h3>{item.original_name}</h3><p>{item.width} × {item.height} · {item.status}</p>
    <p>{new Date(item.created_at).toLocaleString()}</p>
    <button className="secondary" onClick={()=>onView(item)} disabled={busy}>Ver fotografía</button>
    <button onClick={()=>onAnalyze(item)} disabled={busy}>Analizar</button>
  </article>)}</div>;
}
function Evidence({result}) {
  if(!result) return null;
  return <><section id="results" aria-live="polite"><h2>02 · Resultado</h2><div className="result-head">
    {result.score!==null&&<div className="ring" style={{'--progress':result.score+'%'}} aria-hidden="true"><span>{result.score}%</span></div>}
    <div><div className="score">{result.score===null?(Number.isFinite(result.preliminary_score)?result.preliminary_score+'%':'Sin puntuación'):result.score+'%'}</div>{result.score===null&&Number.isFinite(result.preliminary_score)&&<p className="warning">Similitud visual preliminar · no validada</p>}<h3>{result.status||'No concluyente'} · clasificación experimental</h3></div>
  </div><p>Referencia {result.template} · cobertura de métricas {(result.coverage*100).toFixed(0)}% · {result.elapsed_ms} ms</p>
  {typeof result.compared_pixels==='number'&&<p>Regiones fijas: {result.compared_pixels.toLocaleString()} píxeles comparados (área configurada).</p>}
  <ResultMetrics result={result}/>{result.warnings.map((w,i)=><p key={i} className="warning">{w}</p>)}</section>
  <section><h2>03 · Evidencia visual</h2><div className="grid">{[['Vista ortogonal','rectified'],['Gradientes','gradient'],['Registro afín','aligned'],['Corrección elástica','corrected'],['Mapa de anomalías','heatmap']].filter(([,k])=>result[k]).map(([t,k])=><article key={k}><h3>{t}</h3><Canvas src={result[k]} regions={k==='heatmap'?result.regions:[]}/></article>)}</div></section>
  <section><h2>04 · Evidencia matemática</h2>{Object.entries(result).filter(([k])=>!['rectified','gradient','aligned','corrected','heatmap','warnings','score'].includes(k)).map(([k,v])=><details key={k}><summary>{k.replaceAll('_',' ')}</summary><pre>{JSON.stringify(v,null,2)}</pre></details>)}
  {result.analysis_id?<a className="download" href={'/api/analyses/'+result.analysis_id+'/report'} download>Descargar reporte JSON completo</a>:null}</section></>;
}
function App(){
  const [view,setView]=useState('home'),[items,setItems]=useState([]),[history,setHistory]=useState([]),[references,setReferences]=useState([]),[selected,setSelected]=useState(null),[preview,setPreview]=useState(null),[file,setFile]=useState(null),[points,setPoints]=useState([]),[cal,setCal]=useState(''),[reference,setReference]=useState('demo'),[result,setResult]=useState(null),[busy,setBusy]=useState(false),[error,setError]=useState(''),[message,setMessage]=useState(''),[consent,setConsent]=useState(false);
  async function refresh(){ const [a,b,c]=await Promise.all([api('/api/images'),api('/api/analyses'),api('/api/references')]);setItems(a.items);setHistory(b.items);setReferences(c); }
  useEffect(()=>{refresh().catch(e=>setError(e.message))},[]);
  function nav(v){setView(v);setError('');setMessage('');setPreview(null);setResult(null);}
  function choose(item){setSelected(item);setPoints([]);setCal('');setResult(null);setView('analysis');setError('');setPreview(null);}
  async function action(fn){setBusy(true);setError('');setMessage('');try{await fn()}catch(e){setError(e.message)}finally{setBusy(false)}}
  async function upload(){if(!file||!consent)return; await action(async()=>{const body=new FormData();body.append('image',file);const meta=await api('/api/images',{method:'POST',body});setFile(null);setConsent(false);await refresh();setView('gallery');setMessage('Fotografía registrada. Puedes consultarla o analizarla.');setPreview(meta);})}
  async function demo(){await action(async()=>{const res=await fetch('/api/demo/capture30.png');if(!res.ok)throw Error('No se pudo cargar la muestra');const b=await res.blob();const c=await api('/api/demo/capture30.json');const form=new FormData();form.append('image',new File([b],'capture30.png',{type:'image/png'}));const meta=await api('/api/images',{method:'POST',body:form});choose(meta);setReference('demo');setCal(JSON.stringify(c,null,2));setPoints(c.corners);await refresh();setMessage('Muestra de 30° registrada y calibración cargada.');})}
  async function run(){if(!selected)return;await action(async()=>{setResult(null);const o=cal?JSON.parse(cal):{};o.reference=reference;delete o.corners;if(points.length===4)o.corners=points;else if(points.length)throw Error('Selecciona cuatro esquinas o reinicia la selección');const j=await api('/api/images/'+selected.id+'/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(o)});setResult(j);await refresh();requestAnimationFrame(()=>document.getElementById('results')?.scrollIntoView({behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'}));})}
  async function openAnalysis(id){await action(async()=>{setResult(await api('/api/analyses/'+id));setView('history');})}
  return <main><header><small>LABORATORIO FORENSE DIGITAL · PROYECTO 01 · V2.0</small><h1>Verificación documental</h1><p>Gestión de fotografías, análisis matricial y evidencia reproducible. Prototipo académico.</p><nav className="navigation" aria-label="Módulos">{views.map(([id,label])=><button key={id} disabled={busy} aria-current={view===id?'page':undefined} className={view===id?'selected':''} onClick={()=>nav(id)}>{label}</button>)}</nav></header>
  {error&&<p role="alert" className="error">{error}</p>}{message&&<p role="status" className="notice">{message}</p>}{busy&&<p className="busy" role="status"><i className="spinner"/> Procesando solicitud…</p>}
  {view==='home'&&<section><h2>Panel principal</h2><div className="metrics">{[['Fotografías',items.length],['Análisis',history.length],['Referencias disponibles',references.filter(r=>r.ready).length]].map(([k,v])=><div className="metric" key={k}><span>{k}</span><b>{v}</b></div>)}</div><p>Registra una fotografía autorizada o inicia la prueba calibrada del docente.</p><button onClick={()=>nav('register')} disabled={busy}>Registrar fotografía</button><button className="secondary" onClick={demo} disabled={busy}>Cargar prueba de 30°</button></section>}
  {view==='register'&&<section><h2>Registrar fotografía</h2><p>JPG, JPEG o PNG. Máximo 10 MB y 24 megapíxeles. Los originales y análisis se guardan localmente.</p><div className="actions"><input aria-label="Seleccionar fotografía" disabled={busy} type="file" accept="image/jpeg,image/png" onChange={e=>setFile(e.target.files[0]||null)}/></div><label className="check"><input type="checkbox" checked={consent} onChange={e=>setConsent(e.target.checked)} disabled={busy}/> Tengo autorización para registrar esta fotografía.</label><button onClick={upload} disabled={!file||!consent||busy}>Guardar fotografía</button><button className="secondary" onClick={demo} disabled={busy}>Cargar prueba de 30°</button></section>}
  {view==='gallery'&&<section><h2>Documentos registrados</h2><Gallery items={items} busy={busy} onView={setPreview} onAnalyze={choose}/>{preview&&<article className="preview"><h3>{preview.original_name}</h3><img src={preview.file_url} alt="Vista de fotografía"/><button className="secondary" onClick={()=>setPreview(null)}>Cerrar vista</button><button onClick={()=>choose(preview)}>Analizar fotografía</button></article>}</section>}
  {view==='analysis'&&<><section><h2>01 · Selección y captura</h2><Steps file={selected} busy={busy} result={result}/><label>Fotografía registrada<select disabled={busy} value={selected?.id||''} onChange={e=>{const item=items.find(i=>i.id===e.target.value);if(item)choose(item);else setSelected(null)}}><option value="">Seleccionar fotografía</option>{items.map(i=><option value={i.id} key={i.id}>{i.original_name} — {i.id.slice(0,8)}</option>)}</select></label><button className="secondary" onClick={demo} disabled={busy}>Cargar prueba de 30°</button><label>Tipo de referencia<select value={reference} disabled={busy} onChange={e=>{setReference(e.target.value);setResult(null)}}>{references.length?references.map(r=><option key={r.id} value={r.id} disabled={!r.ready}>{r.label}{r.ready?'':' (pendiente)'}</option>):<option value="demo">Muestra didáctica</option>}</select></label>
  {selected&&<><Canvas src={selected.file_url} points={points} onPoint={busy?undefined:p=>setPoints(old=>old.length===4?[p]:[...old,p])}/><p>Esquinas: {points.length}/4. Detección automática por defecto; marca cuatro si es necesario.</p><button disabled={busy} className="secondary" onClick={()=>setPoints([])}>Reiniciar esquinas</button></>}
  <details><summary>Calibración de cámara (opcional, JSON)</summary><textarea disabled={busy} value={cal} onChange={e=>setCal(e.target.value)} placeholder='{"camera_matrix": [[...]], "distortion": [...]}'/></details><button disabled={!selected||busy} onClick={run}>{busy?'Analizando…':'Analizar documento'}</button></section><Evidence result={result}/></>}
  {view==='history'&&<><section><h2>Historial de análisis</h2>{!history.length?<p>No hay análisis guardados.</p>:<div className="grid">{history.map(a=><article key={a.analysis_id}><h3>{a.template}</h3><p>{new Date(a.created_at).toLocaleString()}</p><p>{a.status} · {a.score===null?'Sin puntuación':a.score+'%'}</p><button disabled={busy} onClick={()=>openAnalysis(a.analysis_id)}>Abrir resultado</button><a href={'/api/analyses/'+a.analysis_id+'/report'} download>Descargar JSON</a></article>)}</div>}</section><Evidence result={result}/></>}
  {view==='references'&&<section><h2>Referencias documentales</h2><div className="grid">{references.map(r=><article key={r.id}><h3>{r.label}</h3><p>{r.ready?'Disponible para análisis experimental':'Pendiente de referencia autorizada'}</p>{r.id==='demo'&&<a href="/api/demo/demo.png" download>Descargar muestra didáctica</a>}{r.source&&<p><a href={r.source} target="_blank" rel="noreferrer">Fuente declarada</a></p>}</article>)}</div><p>Las referencias didácticas no certifican autenticidad legal.</p></section>}
  <footer>Uso académico · Red privada · No registrar documentos personales sin autorización.</footer></main>;
}
createRoot(document.getElementById('root')).render(<App/>);

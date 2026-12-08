import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

function withFileUrl(image) {
  return {
    ...image,
    file_url: image.file_url || `/api/images/${image.id}/file`,
  };
}

function asPercent(value) {
  return typeof value === "number" ? `${(value * 100).toFixed(1)}%` : "—";
}

function Metric({ label, value }) {
  return (
    <div className="metric">
      <dt>{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}

function AnalysisResult({ analysis }) {
  return (
    <section className="analysis-panel" aria-label="Resultado del análisis">
      <div className="result-heading">
        <div>
          <p className="eyebrow">Resultado del análisis</p>
          <h2 className="analysis-status">{analysis.status}</h2>
        </div>
        <div className="score-block">
          <p className="eyebrow">Compatibilidad</p>
          <strong className="analysis-score">{analysis.score}%</strong>
        </div>
      </div>

      <p className="analysis-note">
        El score representa compatibilidad visual y geométrica experimental; no es una probabilidad legal de autenticidad.
      </p>

      {analysis.reasons?.length > 0 && (
        <div className="reasons-block">
          <p className="eyebrow">Motivos del resultado</p>
          <ul className="analysis-reasons">
            {analysis.reasons.map((reason) => <li key={reason}>{reason}</li>)}
          </ul>
        </div>
      )}

      <div className="analysis-images">
        <figure>
          <img src={analysis.artifacts.rectified} alt="Vista corregida" />
          <figcaption>Vista corregida</figcaption>
        </figure>
        <figure>
          <img src={analysis.artifacts.aligned} alt="Vista alineada" />
          <figcaption>Vista alineada</figcaption>
        </figure>
        <figure>
          <img src={analysis.artifacts.heatmap} alt="Mapa de calor" />
          <figcaption>Mapa de calor</figcaption>
        </figure>
      </div>

      <details className="technical-details">
        <summary>Ver transformaciones y métricas</summary>
        <dl className="metric-grid">
          <Metric label="Correlación visual" value={analysis.metrics?.correlation?.toFixed?.(3) ?? "—"} />
          <Metric label="Gradientes" value={asPercent(analysis.metrics?.gradient_score)} />
          <Metric label="SVD" value={asPercent(analysis.metrics?.svd_score)} />
          <Metric label="Cobertura geométrica" value={asPercent(analysis.geometry?.coverage)} />
          <Metric label="Coincidencias útiles" value={`${analysis.registration?.inliers ?? 0} / ${analysis.registration?.matches ?? 0}`} />
          <Metric label="Inclinación estimada" value={analysis.pose?.available ? `${analysis.pose.tilt_deg}°` : "No disponible"} />
        </dl>
        <pre>{JSON.stringify({
          transformations: analysis.transformations,
          registration: analysis.registration,
          geometry: analysis.geometry,
          pose: analysis.pose,
        }, null, 2)}</pre>
      </details>
    </section>
  );
}

async function readResponse(response, fallbackMessage) {
  const body = await response.text();
  let data;
  try {
    data = body ? JSON.parse(body) : {};
  } catch {
    throw new Error(`El backend respondió con un formato inválido (${response.status}).`);
  }
  if (!response.ok) {
    throw new Error(data.error || fallbackMessage);
  }
  return data;
}

function App() {
  const [images, setImages] = useState([]);
  const [selectedImage, setSelectedImage] = useState(null);
  const [viewerOpen, setViewerOpen] = useState(false);
  const [analysis, setAnalysis] = useState(null);
  const [analysisError, setAnalysisError] = useState("");
  const [galleryMode, setGalleryMode] = useState(null);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [analysisLoading, setAnalysisLoading] = useState(false);

  async function loadImages() {
    const response = await fetch("/api/images");
    const data = await readResponse(response, "No se pudieron consultar las fotografías.");
    const loadedImages = data.items.map(withFileUrl);
    setImages(loadedImages);
    return loadedImages;
  }

  useEffect(() => {
    loadImages().catch((error) => setMessage(error.message));
  }, []);

  useEffect(() => {
    if (!viewerOpen) return undefined;

    function handleKeyDown(event) {
      if (event.key === "Escape") closeViewer();
    }

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [viewerOpen]);

  async function registerImage(file) {
    setLoading(true);
    setMessage("");

    const formData = new FormData();
    formData.append("image", file);

    try {
      const response = await fetch("/api/images", {
        method: "POST",
        body: formData,
      });
      const data = await readResponse(response, "No se pudo registrar la fotografía.");

      const registeredImage = withFileUrl(data);
      await loadImages();
      setSelectedImage(registeredImage);
      setViewerOpen(true);
      setAnalysis(null);
      setAnalysisError("");
      setGalleryMode(null);
      setMessage(`Registrada: ${data.original_name}`);
    } catch (error) {
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  function handleFileChange(event) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (file) {
      registerImage(file);
    }
  }

  function selectImage(image) {
    setSelectedImage(image);
    setAnalysis(null);
    setAnalysisError("");
    setMessage("");
    const shouldAnalyze = galleryMode === "analyze";
    setGalleryMode(null);
    if (shouldAnalyze) {
      setViewerOpen(false);
      analyzeImage(image);
    } else {
      setViewerOpen(true);
    }
  }

  function closeViewer() {
    setSelectedImage(null);
    setViewerOpen(false);
    setAnalysis(null);
    setAnalysisError("");
  }

  async function analyzeImage(image) {
    setAnalysisLoading(true);
    setAnalysisError("");
    try {
      const response = await fetch(`/api/images/${image.id}/analyze`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reference_id: "bolivia-ci-front" }),
      });
      const data = await readResponse(response, "No se pudo analizar la imagen.");
      setAnalysis(data);
    } catch (error) {
      setAnalysisError(error.message);
    } finally {
      setAnalysisLoading(false);
    }
  }

  return (
    <main className="app-shell">
      <header className="app-header">
        <h1>Autenticación documental</h1>
        <p>Verifica una fotografía frente a una referencia documental</p>
      </header>

      <nav className="action-bar" aria-label="Acciones principales">
        <label className="action-card" title="Registrar una nueva fotografía">
          <span className="action-icon" aria-hidden="true">＋</span>
          <span className="action-copy">
            <strong>Subir imagen</strong>
            <span>Registrar una fotografía</span>
          </span>
          <input
            type="file"
            accept=".jpg,.jpeg,.png,image/jpeg,image/png"
            onChange={handleFileChange}
            disabled={loading}
          />
        </label>

        <button
          className="action-card"
          type="button"
          onClick={() => setGalleryMode((mode) => mode === "view" ? null : "view")}
          aria-expanded={galleryMode === "view"}
          data-active={galleryMode === "view"}
        >
          <span className="action-icon" aria-hidden="true">▦</span>
          <span className="action-copy">
            <strong>Ver imágenes</strong>
            <span>Consultar registros ({images.length})</span>
          </span>
        </button>

        <button
          className="action-card"
          type="button"
          onClick={() => setGalleryMode((mode) => mode === "analyze" ? null : "analyze")}
          aria-expanded={galleryMode === "analyze"}
          data-active={galleryMode === "analyze"}
        >
          <span className="action-icon" aria-hidden="true">⌕</span>
          <span className="action-copy">
            <strong>Analizar imagen</strong>
            <span>Comparar con referencia</span>
          </span>
        </button>
      </nav>

      {message && <p className="message" role="status">{message}</p>}

      {selectedImage && !viewerOpen && !galleryMode && (
        <section className="analysis-main" aria-label="Análisis de la imagen seleccionada">
          <img className="analysis-main-image" src={selectedImage.file_url} alt="Fotografía seleccionada" />
          {analysisLoading && <p className="analysis-loading">Analizando...</p>}
          {analysisError && <p className="analysis-error">{analysisError}</p>}
          {analysis && <AnalysisResult analysis={analysis} />}
        </section>
      )}

      {galleryMode && (
        <section className="image-list" aria-label="Imágenes registradas">
          <div className="section-heading">
            <div>
              <p className="eyebrow">{galleryMode === "analyze" ? "Paso 1" : "Registro"}</p>
              <h2>{galleryMode === "analyze" ? "Selecciona una imagen para analizar" : "Imágenes registradas"}</h2>
            </div>
            <button className="text-button" type="button" onClick={() => setGalleryMode(null)}>
              Cerrar
            </button>
          </div>

          {images.length === 0 ? (
            <p>No hay imágenes registradas.</p>
          ) : (
            <ul>
              {images.map((image, index) => (
                <li key={image.id}>
                  <button className="image-row" type="button" onClick={() => selectImage(image)} aria-label={`Seleccionar fotografía ${index + 1}`}>
                    <img src={image.file_url} alt={`Fotografía ${index + 1}`} />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}

      {!selectedImage && !galleryMode && (
        <p className="empty-state">Selecciona una imagen para verla aquí.</p>
      )}

      {selectedImage && viewerOpen && (
        <div
          className="image-overlay"
          role="dialog"
          aria-modal="true"
          aria-label="Imagen seleccionada"
          onClick={closeViewer}
        >
          <button className="close-button" type="button" onClick={closeViewer} aria-label="Cerrar imagen">
            ×
          </button>
          <div className="image-viewer" onClick={(event) => event.stopPropagation()}>
            <img src={selectedImage.file_url} alt="Fotografía seleccionada" />
          </div>
        </div>
      )}
    </main>
  );
}

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <App />
  </StrictMode>,
);


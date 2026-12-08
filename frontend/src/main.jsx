import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

function withFileUrl(image) {
  return {
    ...image,
    file_url: image.file_url || `/api/images/${image.id}/file`,
  };
}

function AnalysisResult({ analysis }) {
  return (
    <section className="analysis-panel" aria-label="Resultado del análisis">
      <div className="analysis-summary">
        <div>
          <p className="analysis-label">Resultado</p>
          <p className="analysis-status">{analysis.status}</p>
        </div>
        <div>
          <p className="analysis-label">Score</p>
          <p className="analysis-score">{analysis.score}%</p>
        </div>
      </div>

      <p className="analysis-note">
        El score representa compatibilidad visual y geométrica experimental; no es una probabilidad legal de autenticidad.
      </p>

      <ul className="analysis-reasons">
        {analysis.reasons.map((reason) => <li key={reason}>{reason}</li>)}
      </ul>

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

      <details>
        <summary>Ver transformaciones y métricas</summary>
        <pre>{JSON.stringify({
          transformations: analysis.transformations,
          metrics: analysis.metrics,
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
        <p>Registro de fotografías</p>
      </header>

      <nav className="action-bar" aria-label="Acciones principales">
        <label className="icon-button" title="Registrar fotografía">
          <span aria-hidden="true">＋</span>
          <span className="sr-only">Registrar fotografía</span>
          <input
            type="file"
            accept=".jpg,.jpeg,.png,image/jpeg,image/png"
            onChange={handleFileChange}
            disabled={loading}
          />
        </label>

        <button
          className="list-button"
          type="button"
          onClick={() => setGalleryMode((mode) => mode === "view" ? null : "view")}
          aria-expanded={galleryMode === "view"}
        >
          Ver imágenes ({images.length})
        </button>

        <button
          className="list-button"
          type="button"
          onClick={() => setGalleryMode((mode) => mode === "analyze" ? null : "analyze")}
          aria-expanded={galleryMode === "analyze"}
        >
          Analizar imagen
        </button>
      </nav>

      {message && <p className="message" role="status">{message}</p>}

      {selectedImage && !viewerOpen && (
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
            <h2>{galleryMode === "analyze" ? "Seleccionar imagen para analizar" : "Imágenes registradas"}</h2>
            <button type="button" onClick={() => setGalleryMode(null)}>
              Cerrar
            </button>
          </div>

          {images.length === 0 ? (
            <p>No hay imágenes registradas.</p>
          ) : (
            <ul>
              {images.map((image) => (
                <li key={image.id}>
                  <button className="image-row" type="button" onClick={() => selectImage(image)}>
                    <img src={image.file_url} alt="" width="64" height="48" />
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
          <button className="close-button" type="button" onClick={closeViewer}>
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


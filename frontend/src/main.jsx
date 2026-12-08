import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

function withFileUrl(image) {
  return {
    ...image,
    file_url: image.file_url || `/api/images/${image.id}/file`,
  };
}

function App() {
  const [images, setImages] = useState([]);
  const [selectedImage, setSelectedImage] = useState(null);
  const [showList, setShowList] = useState(false);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  async function loadImages() {
    const response = await fetch("/api/images");
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "No se pudieron consultar las fotografías.");
    }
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
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || "No se pudo registrar la fotografía.");
      }

      const registeredImage = withFileUrl(data);
      await loadImages();
      setSelectedImage(registeredImage);
      setShowList(false);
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
    setShowList(false);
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
          onClick={() => setShowList((visible) => !visible)}
          aria-expanded={showList}
        >
          Ver imágenes ({images.length})
        </button>
      </nav>

      {message && <p className="message" role="status">{message}</p>}

      {showList && (
        <section className="image-list" aria-label="Imágenes registradas">
          <div className="section-heading">
            <h2>Imágenes registradas</h2>
            <button type="button" onClick={() => setShowList(false)}>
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
                    <span>
                      <strong>{image.original_name}</strong>
                      <small>
                        {image.width} × {image.height} · {image.status}
                      </small>
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}

      {!selectedImage && !showList && (
        <p className="empty-state">Selecciona una imagen para verla aquí.</p>
      )}

      {selectedImage && (
        <div
          className="image-overlay"
          role="dialog"
          aria-modal="true"
          aria-label="Imagen seleccionada"
          onClick={() => setSelectedImage(null)}
        >
          <button className="close-button" type="button" onClick={() => setSelectedImage(null)}>
            ×
          </button>
          <div className="image-viewer" onClick={(event) => event.stopPropagation()}>
            <img src={selectedImage.file_url} alt={selectedImage.original_name} />
            <p>{selectedImage.original_name}</p>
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


import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";

function App() {
  const [images, setImages] = useState([]);
  const [selectedFile, setSelectedFile] = useState(null);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  async function loadImages() {
    const response = await fetch("/api/images");
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "No se pudieron consultar las fotografías.");
    }
    setImages(data.items);
  }

  useEffect(() => {
    loadImages().catch((error) => setMessage(error.message));
  }, []);

  async function handleSubmit(event) {
    event.preventDefault();
    if (!selectedFile) {
      setMessage("Selecciona una imagen antes de cargarla.");
      return;
    }

    setLoading(true);
    setMessage("");
    const formData = new FormData();
    formData.append("image", selectedFile);

    try {
      const response = await fetch("/api/images", {
        method: "POST",
        body: formData,
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || "No se pudo registrar la fotografía.");
      }

      setSelectedFile(null);
      event.target.reset();
      setMessage(`Fotografía registrada: ${data.original_name}`);
      await loadImages();
    } catch (error) {
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main>
      <h1>Fotografías documentales</h1>

      <form onSubmit={handleSubmit}>
        <label htmlFor="image">Seleccionar fotografía</label>
        <input
          id="image"
          type="file"
          accept=".jpg,.jpeg,.png,image/jpeg,image/png"
          onChange={(event) => setSelectedFile(event.target.files?.[0] || null)}
        />
        <button type="submit" disabled={loading}>
          {loading ? "Cargando..." : "Registrar fotografía"}
        </button>
      </form>

      {message && <p role="status">{message}</p>}

      <h2>Fotografías registradas ({images.length})</h2>
      {images.length === 0 ? (
        <p>No hay fotografías registradas.</p>
      ) : (
        <ul>
          {images.map((image) => (
            <li key={image.id}>
              <img src={image.file_url} alt={image.original_name} width="120" />
              <div>
                <p>{image.original_name}</p>
                <p>
                  {image.width} × {image.height} · {image.status}
                </p>
                <p>{new Date(image.created_at).toLocaleString()}</p>
              </div>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <App />
  </StrictMode>,
);


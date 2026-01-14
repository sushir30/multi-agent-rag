import { useState } from "react";
import { uploadPdf } from "../api";

export default function PdfUploader({ sessionId, onUploaded, onError }) {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);

  async function handleUpload() {
    if (!file) return;

    setLoading(true);
    try {
      const res = await uploadPdf(file, sessionId);

      const baseUrl = import.meta.env.VITE_API_BASE_URL;
      onUploaded(`${baseUrl}${res.pdf_url}`);
    } catch (err) {
      console.error(err);
      onError?.();
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <input
        type="file"
        accept="application/pdf"
        onChange={(e) => setFile(e.target.files[0])}
      />
      <button id="uploadBtn" onClick={handleUpload} disabled={loading}>
        {loading ? "Uploading..." : "Upload PDF"}
      </button>
    </>
  );
}

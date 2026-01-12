import { useEffect, useRef, useState } from "react";
import * as pdfjsLib from "pdfjs-dist";

pdfjsLib.GlobalWorkerOptions.workerSrc =
  "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js";

export default function PdfViewer({ pdfUrl, pageFromChat }) {
  const canvasRef = useRef(null);
  const renderTaskRef = useRef(null);

  const [pdfDoc, setPdfDoc] = useState(null);
  const [page, setPage] = useState(1);

  // Allow chat clicks to jump to page
  useEffect(() => {
    if (pageFromChat) {
      setPage(pageFromChat);
    }
  }, [pageFromChat]);

  useEffect(() => {
    pdfjsLib.getDocument(pdfUrl).promise.then(setPdfDoc);
  }, [pdfUrl]);

  useEffect(() => {
    if (!pdfDoc) return;

    // Cancel previous render
    if (renderTaskRef.current) {
      renderTaskRef.current.cancel();
    }

    pdfDoc.getPage(page).then((p) => {
      const viewport = p.getViewport({ scale: 1.4 });
      const canvas = canvasRef.current;
      const context = canvas.getContext("2d");

      canvas.width = viewport.width;
      canvas.height = viewport.height;

      renderTaskRef.current = p.render({
        canvasContext: context,
        viewport,
      });
    });
  }, [pdfDoc, page]);

  if (!pdfDoc) return null;

  return (
    <>
      <div id="pageInfo">
        <button onClick={() => setPage((p) => Math.max(1, p - 1))}>
          Prev
        </button>
        <span> Page {page} / {pdfDoc.numPages} </span>
        <button onClick={() => setPage((p) => Math.min(pdfDoc.numPages, p + 1))}>
          Next
        </button>
      </div>
      <canvas ref={canvasRef} id="pdfCanvas" />
    </>
  );
}

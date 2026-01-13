import { useState, useRef } from "react";
import PdfUploader from "./components/pdfUploader";
import PdfViewer from "./components/pdfViewer";
import Chat from "./components/chat";

export default function App() {
  const sessionIdRef = useRef(crypto.randomUUID());

  const [pdfUrl, setPdfUrl] = useState(null);
  const [pageFromChat, setPageFromChat] = useState(null);
  const [uploadStatus, setUploadStatus] = useState("");

  return (
    <div className="app-container">
      <header>
        <h2>📄 PDF Chat</h2>
      </header>

      <div className="upload-section">
        <PdfUploader
          sessionId={sessionIdRef.current}
          onUploaded={(url) => {
            setPdfUrl(url);
            setUploadStatus("✅ PDF uploaded");
          }}
          onError={() => setUploadStatus("❌ Upload failed")}
        />
        <span id="uploadStatus">{uploadStatus}</span>
      </div>

      <div className="main-layout">
        <div className="pdf-panel">
          {pdfUrl ? (
            <PdfViewer pdfUrl={pdfUrl} pageFromChat={pageFromChat} />
          ) : (
            <p style={{ padding: "12px" }}>Upload a PDF to view it here</p>
          )}
        </div>

        <div className="chat-panel">
          <Chat
            sessionId={sessionIdRef.current}
            onCitationClick={(page) => setPageFromChat(page)}
          />
        </div>
      </div>
    </div>
  );
}

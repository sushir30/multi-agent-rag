const sessionId = crypto.randomUUID();
console.log("SESSION:", sessionId);

/* =========================
   PDF.js setup
========================= */
pdfjsLib.GlobalWorkerOptions.workerSrc =
  "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js";

const canvas = document.getElementById("pdfCanvas");
const ctx = canvas?.getContext("2d");

let pdfDoc = null;
let currentPage = 1;

/* =========================
   Render PDF page
========================= */
async function renderPage(pageNum) {
  if (!pdfDoc || !ctx) return;

  const page = await pdfDoc.getPage(pageNum);
  const viewport = page.getViewport({ scale: 1.4 });

  canvas.width = viewport.width;
  canvas.height = viewport.height;

  await page.render({
    canvasContext: ctx,
    viewport
  }).promise;
}

function updatePageInfo() {
  const el = document.getElementById("pageInfo");
  if (!el || !pdfDoc) return;
  el.textContent = `Page ${currentPage} of ${pdfDoc.numPages}`;
}

async function loadPDF(url) {
  const loadingTask = pdfjsLib.getDocument(url);
  pdfDoc = await loadingTask.promise;

  currentPage = 1;
  await renderPage(currentPage);
  updatePageInfo();
}

/* =========================
   Upload PDF
========================= */
document.getElementById("uploadBtn")?.addEventListener("click", async () => {
  const fileInput = document.getElementById("pdfInput");
  const status = document.getElementById("uploadStatus");

  if (!fileInput || !status) return;

  if (!fileInput.files.length) {
    alert("Select a PDF first");
    return;
  }

  status.textContent = "Uploading...";
  status.style.color = "blue";

  const formData = new FormData();
  formData.append("file", fileInput.files[0]);
  formData.append("session_id", sessionId);

  try {
    const res = await fetch("/upload", {
      method: "POST",
      body: formData
    });

    const data = await res.json();
    console.log("UPLOAD:", data);

    if (data.pdf_url) {
      await loadPDF(data.pdf_url);
      status.textContent = "Uploaded ✔";
      status.style.color = "green";
    } else {
      throw new Error("No pdf_url returned");
    }
  } catch (err) {
    console.error(err);
    status.textContent = "Upload failed ❌";
    status.style.color = "red";
  }
});

/* =========================
   Navigation
========================= */
document.getElementById("prevPage")?.addEventListener("click", async () => {
  if (!pdfDoc || currentPage <= 1) return;
  currentPage--;
  await renderPage(currentPage);
  updatePageInfo();
});

document.getElementById("nextPage")?.addEventListener("click", async () => {
  if (!pdfDoc || currentPage >= pdfDoc.numPages) return;
  currentPage++;
  await renderPage(currentPage);
  updatePageInfo();
});

async function jumpToPage(pageNum) {
  if (!pdfDoc) return;
  if (pageNum < 1 || pageNum > pdfDoc.numPages) return;

  currentPage = pageNum;
  await renderPage(currentPage);
  updatePageInfo();
}


/* =========================
   Chat
========================= */
const chatBox = document.getElementById("chatBox");
const chatInput = document.getElementById("chatInput");

function addMessage(text, sender, citations = []) {
  if (!chatBox) return;

  const div = document.createElement("div");
  div.className = "msg";

  let enrichedText = text;

  // Inject inline [p.X] markers if missing
  if (sender === "bot" && citations.length > 0) {
    citations.forEach(c => {
      const marker = `[p.${c.page}]`;
      if (!enrichedText.includes(marker)) {
        enrichedText += ` <span class="citation" data-page="${c.page}">${marker}</span>`;
      }
    });
  }

  div.innerHTML = `
    <span class="${sender}">${sender}:</span>
    <div class="msg-text">${enrichedText}</div>
  `;

  chatBox.appendChild(div);
  chatBox.scrollTop = chatBox.scrollHeight;

  // Attach click handlers to citations
  div.querySelectorAll(".citation").forEach(el => {
    el.addEventListener("click", () => {
      const page = parseInt(el.dataset.page);
      jumpToPage(page);
    });

  

  });
}


document.getElementById("sendBtn")?.addEventListener("click", sendMessage);
chatInput?.addEventListener("keydown", e => {
  if (e.key === "Enter") sendMessage();
});

async function sendMessage() {
  if (!chatInput) return;

  const question = chatInput.value.trim();
  if (!question) return;

  addMessage(question, "user");
  chatInput.value = "";

  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: sessionId,
        question
      })
    });

    const data = await res.json();

    addMessage(
      data.answer || data.response || "No response",
      "bot",
      data.citations || []
    );

  } catch (err) {
    console.error(err);
    addMessage("Error getting response", "bot");
  }
}




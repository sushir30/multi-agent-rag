import os
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec
from sentence_transformers import SentenceTransformer
from pdf2image import convert_from_path
import pytesseract
from PIL import Image

# Load secrets
load_dotenv()
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")

# Initialize Pinecone client
pc = Pinecone(api_key=PINECONE_API_KEY)

# Name your Pinecone index
INDEX_NAME = "pdf-index"
DIMENSION = 384  # embedding size of all-MiniLM-L6-v2

# Create index if it doesn't exist
pc = Pinecone(api_key=PINECONE_API_KEY)
index = pc.Index(INDEX_NAME)

# Load Hugging Face embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")

# Function to read PDF and return text


def read_pdf_pages(file_path):
    pages = convert_from_path(file_path, dpi=300)
    extracted = []

    for i, page_img in enumerate(pages, start=1):
        text = pytesseract.image_to_string(page_img)
        if text.strip():
            extracted.append({
                "page": i,
                "text": text
            })

    return extracted

# Function to split text into chunks 
def chunk_text(text, chunk_size=250, overlap=40):
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i:i + chunk_size])
        chunks.append(chunk)
        i += chunk_size - overlap
    return chunks


# Function to embed and store chunks in Pinecone
def embed_and_store(pdf_path: str, session_id: str):
    pages = read_pdf_pages(pdf_path)
    index = pc.Index(INDEX_NAME)

    vectors = []

    for page_data in pages:
        page_number = page_data["page"]
        page_text = page_data["text"]

        chunks = chunk_text(page_text)

        for chunk_id, chunk in enumerate(chunks):
            embedding = model.encode(chunk).tolist()

            vectors.append((
                f"{session_id}_{os.path.basename(pdf_path)}_p{page_number}_{chunk_id}",
                embedding,
                {
                    "text": chunk,
                    "source": os.path.basename(pdf_path),
                    "page": page_number,
                    "session_id": session_id   # 🔥 IMPORTANT
                }
            ))

    index.upsert(vectors=vectors)
    print(f"[UPLOAD] Inserted {len(vectors)} chunks for session={session_id}")



if __name__ == "__main__":
    embed_and_store("sample.pdf")
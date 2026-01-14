FROM python:3.11-slim

# -------------------------
# System dependencies (PDF + OCR)
# -------------------------
RUN apt-get update && apt-get install -y \
    build-essential \
    poppler-utils \
    tesseract-ocr \
    libtesseract-dev \
    && rm -rf /var/lib/apt/lists/*

# -------------------------
# Set working directory
# -------------------------
WORKDIR /app

# -------------------------
# Upgrade pip
# -------------------------
RUN pip install --upgrade pip

# -------------------------
# Install Python dependencies
# -------------------------
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# -------------------------
# Copy app code
# -------------------------
COPY app ./app

# -------------------------
# Expose port
# -------------------------
#EXPOSE 8000
# -------------------------
# Copy frontend build
COPY frontend_build ./frontend_build
# -------------------------
# Run FastAPI
# -------------------------
#CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
EXPOSE 7860

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]


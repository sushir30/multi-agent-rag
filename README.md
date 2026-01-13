---
title: Multi-Agent RAG
emoji: 🤖
colorFrom: blue
colorTo: green
sdk: fastapi
sdk_version: "0.104.2"
app_file: backend/Dockerfile
pinned: false
---

# 📄 Multi-Agent RAG – Chat with Your PDF

A full-stack **Retrieval-Augmented Generation (RAG)** application that allows users to upload a PDF, ask natural-language questions, and receive grounded answers with **page-level citations** that link back to the source document.

This project is designed as a **demo-focused, interview-ready system** showcasing modern LLM pipelines, agentic reasoning, and containerized deployment.

---

## 🚀 Features

- 📤 Upload PDF documents
- 💬 Chat with the PDF using natural language
- 📑 Page-level citations with clickable page jumps
- 🧠 RAG pipeline with retrieval + LLM reasoning
- ⚡ Session-based rate limiting & query caps
- 🐳 Dockerized frontend & backend (separate containers)

---

## 🧠 Architecture Overview

Browser (React + PDF.js)
|
| REST API
v
FastAPI Backend
|
|-- PDF upload & parsing
|-- Embedding + vector retrieval
|-- LLM reasoning agent
|
Temporary PDF storage (inside container)

📌 **Note:**  
PDFs are intentionally stored **temporarily** inside the backend container.  
This keeps the system simple and cost-safe for demos and portfolios.

---

## 🛠 Tech Stack

### Frontend
- React (Vite)
- PDF.js
- JavaScript (ES6+)

### Backend
- FastAPI
- Python
- HuggingFace LLM API 
- Pinecone Vector DB

### DevOps
- Docker
- Docker Compose
- Git & GitHub

---

## Rate limiting and query caps
- Each session has limited questions
- Prevents abuse and excessive LLM Usage
- Implemented server side in FastAPI







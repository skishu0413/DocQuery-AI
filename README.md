# 🔍 DocQuery-AI: End-to-End RAG Document Search Engine

[![Python](https://img.shields.io/badge/Python-3.14-blue.svg?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.140-green.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-blue.svg?logo=react&logoColor=white)](https://react.dev/)
[![ChromaDB](https://img.shields.io/badge/VectorDB-Chroma-orange.svg?logo=sqlite&logoColor=white)](https://www.trychroma.com/)
[![LangGraph](https://img.shields.io/badge/Agent-LangGraph-purple.svg?logo=graph-database&logoColor=white)](https://langchain-ai.github.io/langgraph/)
[![Environment](https://img.shields.io/badge/Env-UV-cyan.svg?logo=rust&logoColor=white)](https://github.com/astral-sh/uv)

DocQuery-AI is a production-grade, modular Retrieval-Augmented Generation (RAG) system that allows users to index, search, and chat with their PDF and plain text documents. The system computes statistical semantic sentence breaks, indexes chunks in a local vector database, and uses a stateful LangGraph conversation workflow to answer queries with precise, interactive source citations.

---

## 🏗️ Architecture Flow

<p align="center">
  <img src="docs/architecture.jpg" width="100%" alt="DocQuery-AI 3D Architecture Visual" />
</p>

For system sequence steps and detailed JSON request/response schemas, refer to the [System Architecture Flow Document](docs/architecture_flow.md).

---

## ✨ Features

> [!NOTE]
> Designed with modularity in mind to support seamless extension of loading processors and embedding vectors.

* **Statistical Semantic Chunking**: Splits documents by tracking cosine similarities between sentence embeddings using `gemini-embedding-001`. Breakpoints are identified dynamically using percentile deviations, preserving local paragraph contexts.
* **Native API Batching & Rate-Limit Protection**: Utilizes the modern `google-genai` SDK to bundle up to 90 text chunks into single native API requests. This resolves the `RESOURCE_EXHAUSTED` (429) rate limits commonly found on Google API free tiers.
* **Vector Store Storage**: Uses persistent local ChromaDB collections with cosine similarity matrices.
* **LangGraph Conversational Coordination**: Runs a stateful session graph managing chat history, context injection, and structured prompt engineering.
* **Citations & Verification**: Assistant answers include inline superscript citations (e.g. `[1]`). Clicking a citation opens a sliding drawer that displays the verified source document snippet, page number, and similarity score.
* **Cyber-Industrial Dark Mode UI**: A premium, non-generic dark mode interface using responsive panels, glowing glassmorphic elements, file scanning animations, and smooth transitions.
* **Dual API Key Configuration**: Supports server-level `.env` credentials or client-provided keys input directly through the browser.

---

## 🛠️ Technology Stack

| Component | Technology | Role |
| :--- | :--- | :--- |
| **LLM & Embeddings** | [Google Gemini API](https://ai.google.dev/) | `gemini-3.5-flash` for answering & `gemini-embedding-001` via native `google-genai` SDK |
| **Runtime & Dependencies** | [UV](https://github.com/astral-sh/uv) | High-speed Python package resolver & virtual environment runner |
| **Web Server** | [FastAPI](https://fastapi.tiangolo.com/) | High-performance asynchronous REST API backend |
| **Agent / Orchestrator** | [LangGraph](https://langchain-ai.github.io/langgraph/) | Stateful, conversational RAG routing and retrieval graph |
| **Vector DB** | [ChromaDB](https://www.trychroma.com/) | Persistent local storage for vector embeddings & similarity search |
| **Document Parser** | [PyPDF](https://pypdf.readthedocs.io/) | Lightweight PDF parser and text extraction utility |
| **Frontend Framework**| [React](https://react.dev/) / [Vite](https://vite.dev/) | Bundler and reactive user interface |
| **Styling & Icons** | Vanilla CSS / [Lucide](https://lucide.dev/) | Custom styled elements and clean SVG symbols |

---

## 🚀 Getting Started

### Prerequisites
* **Node.js** (v18+) & **npm**
* **Python** (3.12+) & **uv**
* **Gemini API Key** (Get one from [Google AI Studio](https://aistudio.google.com/))

### 1. Repository Setup & Environment
Create a `.env` file in the root folder based on the example:
```bash
cp .env.example .env
```
Open the `.env` file and insert your Google Gemini API Key:
```env
GEMINI_API_KEY=your_actual_key_here
```

### 2. Run the FastAPI Backend
Initialize python dependencies and start the Uvicorn server:
```bash
# Sync packages into the virtual environment
uv sync

# Run the backend API server
.venv/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```
The API documentation will be available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

### 3. Run the Frontend App
Open a new terminal window, navigate to the frontend folder, install npm packages, and run Vite:
```bash
cd frontend
npm install
npm run dev
```
Open your browser and navigate to the application dashboard: **[http://localhost:5173/](http://localhost:5173/)**

---

## 🔌 API Documentation

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| `POST /api/v1/upload` | `POST` | Uploads a `.pdf` or `.txt` file, chunks it, and indexes it in Chroma. |
| `GET /api/v1/files` | `GET` | Returns list of currently indexed filenames, chunk counts, and estimated sizes. |
| `DELETE /api/v1/files/{filename}` | `DELETE` | Removes all indexed vector chunks belonging to the specified file. |
| `POST /api/v1/chat` | `POST` | Runs RAG pipeline with chat history context. |

---

## 📁 Directory Structure

```
DocQuery-AI/
  ├── pyproject.toml         # UV python package config
  ├── uv.lock                # Locked python dependencies
  ├── .env                   # Local server configurations
  ├── verify_rag.py          # Backend pipeline mock validation script
  ├── db/                    # Local persistent Chroma database files (Git ignored)
  ├── temp/                  # Temp storage for parsing processes (Git ignored)
  ├── backend/
  │   └── app/
  │       ├── main.py        # FastAPI endpoints & startup
  │       ├── config.py      # Environment variables & constants
  │       ├── schemas.py     # Pydantic schemas
  │       ├── document_processor.py # Sentence parser & Semantic Chunker
  │       ├── vector_store.py # Chroma DB search & management wrapper
  │       └── llm_chain.py   # LangGraph execution workflow
  └── frontend/              # Vite + React UI project
      ├── index.html         # Custom typography & web manifest metadata
      ├── src/
      │   ├── App.jsx        # Main layout & API state coordinators
      │   ├── index.css      # Design tokens, variables & animations
      │   └── components/    # Reusable modular UI widgets
```

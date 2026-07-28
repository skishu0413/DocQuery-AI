# DocQuery-AI: System Architecture & Data Flows

This document details the end-to-end architecture, user use cases, and logic flow states of the DocQuery-AI Retrieval-Augmented Generation (RAG) system. It outlines the **System-Wide Use Cases**, **Document Ingestion Pipeline**, and **Conversational QA & Retrieval Flow**.

---

## 1. High-Level Architecture & Use Case Flow

DocQuery-AI divides tasks between an independent **FastAPI REST Backend** and a **React + Vite Frontend**. The diagram below details how user inputs are mapped across UI components, backend validation routers, and external or local data engines:

![diagram](./architecture_flow-1.png)

---

## 2. Ingestion Pipeline Flow (PDF/TXT)

When a document is uploaded, it must pass through a strict ingestion workflow before indexation. This case flow diagram outlines the success pathways, file checks, key verifications, and embedding fallbacks:

![diagram](./architecture_flow-2.png)

### Ingestion Details:
* **Sliding Window Sentences**: To generate contextual embeddings, sentence $i$ is represented as `sentence[i-1] + sentence[i] + sentence[i+1]` before vectorization.
* **Percentile Threshold**: The threshold is dynamic. Let $D$ be the array of cosine distances between adjacent sentence vectors. The splitting limit is:
  $$\text{Threshold} = P_{80}(D)$$
* **Fallback**: If the Gemini API key is missing or calls fail, the chunker falls back to character-based recursive chunking (maximum 1,000 characters per chunk) and Chroma automatically downloads a local `all-MiniLM-L6-v2` ONNX model to compute embeddings offline.

---

## 3. Conversational QA & Retrieval Flow (LangGraph)

The query engine is modeled as a stateful routing graph that decides whether to perform similarity retrieval based on query intent and database contents:

![diagram](./architecture_flow-3.png)

### Graph Execution Cycle:
1. **Routing**: Check if files are indexed. If the database is empty, skip retrieval.
2. **Context Retrieval**: Query Chroma DB with the embedded user query. Return top 4 matching chunks:
   ```json
   {
     "text": "ChromaDB is integrated as a local vector database...",
     "source": "docquery_overview.txt",
     "page": 1,
     "chunk_index": 0,
     "score": 0.6268
   }
   ```
3. **LLM Execution**: System message instructs Gemini to reply using *only* the retrieved context and append the matching source number in brackets, e.g., `[1]`.
4. **Citations Extraction**:
   * **Text Regex**: `re.findall(r'\[(\d+)\]', answer_text)`
   * The list of unique matched indices is mapped to the context array, appending their details (file name, page, text snippet) to the response payload.

---

## 4. API Request/Response Contracts

### Chat Pipeline (`POST /api/v1/chat`)

* **Request Payload**:
```json
{
  "query": "What database does DocQuery-AI use?",
  "history": [
    {
      "role": "user",
      "content": "Hello!"
    },
    {
      "role": "assistant",
      "content": "Hello! I am happy to help you. What would you like to know?"
    }
  ]
}
```

* **Response Payload**:
```json
{
  "answer": "DocQuery-AI uses ChromaDB as its local vector database [1].",
  "citations": [
    {
      "id": 1,
      "source": "docquery_overview.txt",
      "page": 1,
      "chunk_index": 0,
      "text": "The backend of DocQuery-AI is constructed using FastAPI... For database storage, ChromaDB is integrated to act as a local vector database."
    }
  ]
}
```

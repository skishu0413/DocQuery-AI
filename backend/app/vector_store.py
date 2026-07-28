import os
import time
import chromadb
from typing import List, Dict, Any
from backend.app.config import settings
from google import genai

class VectorStoreManager:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or settings.GEMINI_API_KEY
        
        # Ensure DB directory exists
        os.makedirs(settings.CHROMA_DB_DIR, exist_ok=True)
        
        self.client = chromadb.PersistentClient(path=settings.CHROMA_DB_DIR)
        self.embeddings_client = None
        
        if self.api_key:
            try:
                self.embeddings_client = genai.Client(api_key=self.api_key)
            except Exception as e:
                print(f"Warning: Failed to initialize Google GenAI Client in Vector Store: {e}")

        # Initialize Collection
        # cosine distance is default when "hnsw:space" is "cosine".
        # Chroma distance = 1 - cosine_similarity.
        self.collection = self.client.get_or_create_collection(
            name=settings.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )

    def _embed_documents_with_rate_limit(self, texts: List[str], batch_size: int = 90, delay_seconds: float = 1.0) -> List[List[float]]:
        if not self.embeddings_client:
            return []
        embeddings = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i+batch_size]
            try:
                response = self.embeddings_client.models.embed_content(
                    model="gemini-embedding-001",
                    contents=batch
                )
                batch_embeddings = [emb.values for emb in response.embeddings]
                embeddings.extend(batch_embeddings)
            except Exception as e:
                print(f"Error calling native embedding in vector store: {e}")
                raise e
            if i + batch_size < len(texts):
                time.sleep(delay_seconds)
        return embeddings

    def add_documents(self, chunks: List[Dict[str, Any]]) -> None:
        """
        Embeds and adds chunked documents into Chroma.
        Each chunk is {"text": str, "source": str, "page": int, "chunk_index": int}
        """
        if not chunks:
            return

        ids = []
        texts = []
        metadatas = []
        embeddings = []

        # Precompute embeddings using Gemini API if key is present
        if self.embeddings_client:
            texts_to_embed = [chunk["text"] for chunk in chunks]
            try:
                embeddings = self._embed_documents_with_rate_limit(texts_to_embed)
            except Exception as e:
                print(f"Error generating embeddings during document insertion: {e}")
                raise e

        for chunk in chunks:
            # Create a unique ID based on file and chunk index
            doc_id = f"{chunk['source']}_chunk_{chunk['chunk_index']}"
            ids.append(doc_id)
            texts.append(chunk["text"])
            metadatas.append({
                "source": chunk["source"],
                "page": int(chunk["page"]) if chunk["page"] is not None else 1,
                "chunk_index": int(chunk["chunk_index"])
            })

        if embeddings:
            self.collection.add(
                ids=ids,
                documents=texts,
                metadatas=metadatas,
                embeddings=embeddings
            )
        else:
            self.collection.add(
                ids=ids,
                documents=texts,
                metadatas=metadatas
            )

    def query_similarity(self, query_text: str, k: int = 4) -> List[Dict[str, Any]]:
        """
        Performs semantic search and returns top k results with similarity scores.
        """
        query_embedding = None
        if self.embeddings_client:
            try:
                response = self.embeddings_client.models.embed_content(
                    model="gemini-embedding-001",
                    contents=query_text
                )
                query_embedding = response.embeddings[0].values
            except Exception as e:
                print(f"Error embedding query: {e}. Falling back to Chroma local embedding search.")

        if query_embedding:
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=k
            )
        else:
            results = self.collection.query(
                query_texts=[query_text],
                n_results=k
            )

        parsed_results = []
        if results and "documents" in results and results["documents"]:
            docs = results["documents"][0]
            metadatas = results["metadatas"][0]
            ids = results["ids"][0]
            # Chroma distances represent (1 - cosine_similarity) if hnsw:space is cosine.
            distances = results["distances"][0] if "distances" in results and results["distances"] else [1.0] * len(docs)

            for i in range(len(docs)):
                similarity_score = max(0.0, min(1.0, 1.0 - distances[i]))
                parsed_results.append({
                    "id": ids[i],
                    "text": docs[i],
                    "source": metadatas[i].get("source", "unknown"),
                    "page": metadatas[i].get("page", 1),
                    "chunk_index": metadatas[i].get("chunk_index", 0),
                    "score": round(similarity_score, 4)
                })

        return parsed_results

    def delete_document(self, filename: str) -> None:
        """
        Deletes all chunks belonging to a specific filename from the vector store.
        """
        self.collection.delete(
            where={"source": filename}
        )

    def get_indexed_files(self) -> List[Dict[str, Any]]:
        """
        Lists all unique files indexed in the vector store and their chunk count.
        """
        results = self.collection.get(include=["metadatas"])
        
        files_map = {}
        if results and "metadatas" in results and results["metadatas"]:
            for meta in results["metadatas"]:
                source = meta.get("source")
                if not source:
                    continue
                if source not in files_map:
                    files_map[source] = {
                        "filename": source,
                        "chunk_count": 0,
                        "size_bytes": 0, # Will be filled from filesystem if possible, or mocked
                        "uploaded_at": "N/A"
                    }
                files_map[source]["chunk_count"] += 1
                
        return list(files_map.values())

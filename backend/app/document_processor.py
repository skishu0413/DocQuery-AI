import re
import time
import numpy as np
from typing import List, Dict, Any, Tuple
import pypdf
from backend.app.config import settings
from google import genai

class SemanticChunker:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.client = None
        if self.api_key:
            try:
                self.client = genai.Client(api_key=self.api_key)
            except Exception as e:
                print(f"Warning: Failed to initialize Google GenAI Client: {e}")

    def _embed_documents_with_rate_limit(self, texts: List[str], batch_size: int = 90, delay_seconds: float = 1.0) -> List[List[float]]:
        if not self.client:
            return []
        embeddings = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i+batch_size]
            try:
                response = self.client.models.embed_content(
                    model="gemini-embedding-001",
                    contents=batch
                )
                batch_embeddings = [emb.values for emb in response.embeddings]
                embeddings.extend(batch_embeddings)
            except Exception as e:
                print(f"Error calling native embedding: {e}")
                raise e
            if i + batch_size < len(texts):
                time.sleep(delay_seconds)
        return embeddings
        
    def _split_into_sentences(self, text: str) -> List[str]:
        # Split text by sentence endings (. ! ?) while handling abbreviations, decimals, etc.
        sentence_endings = re.compile(r'(?<!\w\.\w.)(?<![A-Z][a-z]\.)(?<=\.|\?)\s')
        sentences = sentence_endings.split(text)
        return [s.strip() for s in sentences if s.strip()]

    def _cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return float(np.dot(a, b) / (norm_a * norm_b))

    def _fallback_chunking(self, sentences_with_pages: List[Dict[str, Any]], max_chars: int = 1000) -> List[Dict[str, Any]]:
        """Fallback to basic character-based chunking if embeddings are unavailable or fail."""
        chunks = []
        current_chunk_sentences = []
        current_char_count = 0
        chunk_idx = 0
        
        for sentence_data in sentences_with_pages:
            sentence_text = sentence_data["text"]
            sentence_len = len(sentence_text)
            
            if current_char_count + sentence_len > max_chars and current_chunk_sentences:
                # Flush current chunk
                combined_text = " ".join([s["text"] for s in current_chunk_sentences])
                first_page = current_chunk_sentences[0]["page"]
                chunks.append({
                    "text": combined_text,
                    "page": first_page,
                    "chunk_index": chunk_idx
                })
                chunk_idx += 1
                current_chunk_sentences = [sentence_data]
                current_char_count = sentence_len
            else:
                current_chunk_sentences.append(sentence_data)
                current_char_count += sentence_len + 1  # Add space
                
        if current_chunk_sentences:
            combined_text = " ".join([s["text"] for s in current_chunk_sentences])
            first_page = current_chunk_sentences[0]["page"]
            chunks.append({
                "text": combined_text,
                "page": first_page,
                "chunk_index": chunk_idx
            })
            
        return chunks

    def chunk_document(self, sentences_with_pages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Groups sentences semantically using distance thresholds of consecutive sentence embeddings.
        Each sentence_with_pages is a dict: {"text": str, "page": int}
        """
        if not self.client or len(sentences_with_pages) < 3:
            return self._fallback_chunking(sentences_with_pages)
            
        try:
            # 1. Prepare combined sentences (sliding window of sentence[i-1] + sentence[i] + sentence[i+1])
            # to provide contextual embeddings
            combined_sentences = []
            for i in range(len(sentences_with_pages)):
                context_sentences = []
                if i > 0:
                    context_sentences.append(sentences_with_pages[i-1]["text"])
                context_sentences.append(sentences_with_pages[i]["text"])
                if i < len(sentences_with_pages) - 1:
                    context_sentences.append(sentences_with_pages[i+1]["text"])
                combined_sentences.append(" ".join(context_sentences))
            
            # 2. Get embeddings in batches with rate-limiting
            embeddings = self._embed_documents_with_rate_limit(combined_sentences)
            embeddings_arr = [np.array(emb) for emb in embeddings]
            
            # 3. Calculate distances between adjacent sentence embeddings
            distances = []
            for i in range(len(embeddings_arr) - 1):
                similarity = self._cosine_similarity(embeddings_arr[i], embeddings_arr[i+1])
                distances.append(1.0 - similarity)
            
            # 4. Determine splitting threshold dynamically using percentile
            if distances:
                threshold = np.percentile(distances, settings.CHUNKER_PERCENTILE_THRESHOLD)
            else:
                threshold = 0.5
                
            # 5. Split sentences into semantic chunks
            chunks = []
            current_chunk_sentences = [sentences_with_pages[0]]
            chunk_idx = 0
            
            for i in range(len(distances)):
                sentence_data = sentences_with_pages[i+1]
                distance = distances[i]
                
                # Check character size limit to prevent overly long chunks
                current_length = sum(len(s["text"]) for s in current_chunk_sentences)
                
                if distance > threshold or current_length > settings.CHUNKER_DEFAULT_MAX_TOKENS * 4:
                    # Create chunk
                    combined_text = " ".join([s["text"] for s in current_chunk_sentences])
                    first_page = current_chunk_sentences[0]["page"]
                    chunks.append({
                        "text": combined_text,
                        "page": first_page,
                        "chunk_index": chunk_idx
                    })
                    chunk_idx += 1
                    current_chunk_sentences = [sentence_data]
                else:
                    current_chunk_sentences.append(sentence_data)
            
            # Flush the last chunk
            if current_chunk_sentences:
                combined_text = " ".join([s["text"] for s in current_chunk_sentences])
                first_page = current_chunk_sentences[0]["page"]
                chunks.append({
                    "text": combined_text,
                    "page": first_page,
                    "chunk_index": chunk_idx
                })
                
            return chunks
            
        except Exception as e:
            print(f"Warning: Semantic chunking failed, using fallback: {e}")
            return self._fallback_chunking(sentences_with_pages)

def process_file(file_path: str, filename: str, api_key: str | None = None) -> List[Dict[str, Any]]:
    """
    Parses a PDF or TXT file and applies semantic chunking.
    Returns list of chunks with complete metadata:
    {"text": str, "source": str, "page": int, "chunk_index": int}
    """
    sentences_with_pages: List[Dict[str, Any]] = []
    
    if filename.lower().endswith(".pdf"):
        with open(file_path, "rb") as f:
            reader = pypdf.PdfReader(f)
            for page_num, page in enumerate(reader.pages, start=1):
                text = page.extract_text()
                if not text:
                    continue
                
                # Split this page's text into sentences
                sentence_splitter = SemanticChunker(api_key)
                sentences = sentence_splitter._split_into_sentences(text)
                for sentence in sentences:
                    sentences_with_pages.append({
                        "text": sentence,
                        "page": page_num
                    })
    else:
        # Standard text file
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
            sentence_splitter = SemanticChunker(api_key)
            sentences = sentence_splitter._split_into_sentences(text)
            for sentence in sentences:
                sentences_with_pages.append({
                    "text": sentence,
                    "page": 1  # Text files only have one logical page
                })
                
    if not sentences_with_pages:
        return []
        
    chunker = SemanticChunker(api_key)
    raw_chunks = chunker.chunk_document(sentences_with_pages)
    
    # Enrich with source information
    final_chunks = []
    for chunk in raw_chunks:
        final_chunks.append({
            "text": chunk["text"],
            "source": filename,
            "page": chunk["page"],
            "chunk_index": chunk["chunk_index"]
        })
        
    return final_chunks

import os
import sys
from dotenv import load_dotenv

# Add workspace to python path so we can import app modules
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

# Load environmental variables
load_dotenv()

from backend.app.config import settings
from backend.app.document_processor import process_file
from backend.app.vector_store import VectorStoreManager
from backend.app.llm_chain import run_rag_pipeline

def create_sample_file(path: str):
    text_content = (
        "DocQuery-AI Architecture Overview.\n"
        "DocQuery-AI is a modular Retrieval-Augmented Generation application built for searching documents.\n"
        "The backend of DocQuery-AI is constructed using FastAPI, which provides high-performance endpoints. "
        "For database storage, ChromaDB is integrated to act as a local vector database.\n"
        "The system splits documents semantically by calculating the cosine similarity of sentence embeddings. "
        "This ensures that context is preserved within coherent text blocks.\n"
        "For conversation and retrieval flow coordination, DocQuery-AI utilizes LangGraph. "
        "LangGraph manages the state of the session and coordinates retrieval queries with the LLM.\n"
        "The frontend is implemented in React with Vite and styled using Vanilla CSS to give a modern dashboard aesthetic.\n"
    )
    with open(path, "w", encoding="utf-8") as f:
        f.write(text_content)
    print(f"Created sample text file at: {path}")

def run_verification():
    print("--- Starting DocQuery-AI Verification ---")
    
    # 1. Check API Key
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY or GOOGLE_API_KEY is not set in your environment or .env file.")
        print("Because the local Chroma collection is initialized with 3072 dimensions (using gemini-embedding-001),")
        print("running this script in offline fallback mode (which uses Chroma's 384-dimension default) will cause a dimension mismatch.")
        print("\nPlease configure your Gemini API Key in the .env file or export it in your shell (e.g. export GEMINI_API_KEY=...) to run this pipeline test.")
        sys.exit(1)
    else:
        print("Gemini API Key detected. Performing full semantic chunking & LLM generation test.")
        
    # 2. Create sample document
    sample_filename = "docquery_overview.txt"
    sample_path = os.path.join(os.path.dirname(__file__), sample_filename)
    create_sample_file(sample_path)
    
    try:
        # 3. Process file and chunk it
        print("\n1. Testing Document Processor (Semantic Chunker)...")
        chunks = process_file(sample_path, sample_filename, api_key=api_key)
        print(f"Document chunking complete. Total chunks generated: {len(chunks)}")
        for idx, chunk in enumerate(chunks):
            print(f"  Chunk [{idx}] (Page {chunk['page']}): {chunk['text'][:120]}...")
            
        # 4. Add to Vector Store
        print("\n2. Testing ChromaDB Vector Store...")
        vstore = VectorStoreManager(api_key=api_key)
        
        # Clear existing entries for this file to make test idempotent
        vstore.delete_document(sample_filename)
        
        # Add new chunks
        vstore.add_documents(chunks)
        print("Indexed chunks in Chroma collection.")
        
        # Query files list
        files = vstore.get_indexed_files()
        print(f"Currently indexed files in Vector Store: {files}")
        
        # Query similarity
        query_text = "What database does DocQuery-AI use?"
        print(f"\n3. Testing Semantic Search query: '{query_text}'")
        search_results = vstore.query_similarity(query_text, k=2)
        print(f"Semantic search returned {len(search_results)} results:")
        for res in search_results:
            print(f"  - Score: {res['score']:.4f} | Source: {res['source']} (Page {res['page']})")
            print(f"    Text: {res['text'][:150]}...")
            
        # 5. Run LangGraph pipeline
        if api_key:
            print("\n4. Testing LangGraph RAG generation...")
            chat_history = [
                {"role": "user", "content": "Hello! I have some questions about DocQuery-AI."},
                {"role": "assistant", "content": "Hello! I am happy to help you. What would you like to know?"}
            ]
            response = run_rag_pipeline(query=query_text, history=chat_history, api_key=api_key)
            
            print("\n--- LLM Response ---")
            print(response["answer"])
            print("--------------------")
            print("Citations Extracted:")
            for cit in response["citations"]:
                print(f"  - {cit['source']} (Page {cit['page']}): {cit['text'][:80]}...")
        else:
            print("\nSkipping LangGraph generation test (no API Key available).")
            
        print("\nVerification successful!")
        
    except Exception as e:
        print(f"\nERROR: Verification failed with exception: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
        
    finally:
        # Cleanup sample file
        if os.path.exists(sample_path):
            os.remove(sample_path)
            print(f"\nCleaned up sample text file: {sample_path}")

if __name__ == "__main__":
    run_verification()

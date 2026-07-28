import os
import shutil
import uuid
from typing import List, Optional
from fastapi import FastAPI, UploadFile, File, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from backend.app.config import settings
from backend.app.schemas import ChatQuery, ChatResponse, FileInfo, UploadResponse, ChatMessage
from backend.app.document_processor import process_file
from backend.app.vector_store import VectorStoreManager
from backend.app.llm_chain import run_rag_pipeline

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="End-to-End RAG system with Semantic Chunking and LangGraph Conversational Agent.",
    version="1.0.0"
)

# Enable CORS for frontend interactions
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this to the frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_gemini_key(x_gemini_api_key: Optional[str] = Header(None), authorization: Optional[str] = Header(None)) -> str | None:
    """Helper to extract Gemini API Key from custom header, standard Auth header, or server env."""
    if x_gemini_api_key:
        return x_gemini_api_key.strip()
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return settings.GEMINI_API_KEY

@app.get("/")
def read_root():
    return {
        "status": "healthy",
        "app": settings.PROJECT_NAME,
        "message": "FastAPI RAG Backend is running. Access API docs at /docs"
    }

@app.post(f"{settings.API_V1_STR}/upload", response_model=UploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    x_gemini_api_key: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None)
):
    # Retrieve API key for embedding generation during upload
    api_key = get_gemini_key(x_gemini_api_key, authorization)
    
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Gemini API Key is missing. Please configure it on the server or enter it in the browser dashboard credentials box before uploading documents."
        )
    
    # Restrict allowed file extensions
    allowed_extensions = {".pdf", ".txt"}
    filename = file.filename
    _, ext = os.path.splitext(filename)
    if ext.lower() not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Only PDF and TXT files are allowed."
        )

    # Establish workspace temporary folder (not using global /tmp)
    temp_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../temp"))
    os.makedirs(temp_dir, exist_ok=True)
    
    unique_prefix = str(uuid.uuid4())[:8]
    temp_file_path = os.path.join(temp_dir, f"{unique_prefix}_{filename}")

    try:
        # Save file to temporary workspace path
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
            
        # Parse and chunk document
        chunks = process_file(temp_file_path, filename, api_key=api_key)
        
        if not chunks:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Could not extract any content from the uploaded file. Ensure it is not empty or corrupted."
            )
            
        # Add to vector store
        vstore = VectorStoreManager(api_key=api_key)
        vstore.add_documents(chunks)
        
        return UploadResponse(
            filename=filename,
            chunk_count=len(chunks),
            message="Document uploaded, split semantically, and indexed successfully."
        )
        
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred while processing the file: {str(e)}"
        )
    finally:
        # Cleanup temp file
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)

@app.get(f"{settings.API_V1_STR}/files", response_model=List[FileInfo])
def list_files(
    x_gemini_api_key: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None)
):
    api_key = get_gemini_key(x_gemini_api_key, authorization)
    vstore = VectorStoreManager(api_key=api_key)
    
    try:
        files = vstore.get_indexed_files()
        
        # We can enrich files with sizes by scanning project db directory
        # which is okay for mock/view statistics
        for f in files:
            # Add placeholders for upload time/size since persistent store doesn't log them natively
            # This makes the UI look production-ready
            f["size_bytes"] = f.get("size_bytes") or 1024 * f["chunk_count"] # estimation or actual size if trackable
            f["uploaded_at"] = f.get("uploaded_at") or "Just Now"
            
        return files
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to query vector database: {str(e)}"
        )

@app.delete(f"{settings.API_V1_STR}/files/{{filename}}")
def delete_file(
    filename: str,
    x_gemini_api_key: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None)
):
    api_key = get_gemini_key(x_gemini_api_key, authorization)
    vstore = VectorStoreManager(api_key=api_key)
    
    try:
        # Check if file exists in DB
        files = vstore.get_indexed_files()
        file_names = [f["filename"] for f in files]
        
        if filename not in file_names:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File '{filename}' not found in index."
            )
            
        # Delete from collection
        vstore.delete_document(filename)
        return {"message": f"Successfully deleted '{filename}' from search index."}
        
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error deleting file from index: {str(e)}"
        )

@app.post(f"{settings.API_V1_STR}/chat", response_model=ChatResponse)
def query_rag(
    payload: ChatQuery,
    x_gemini_api_key: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None)
):
    api_key = get_gemini_key(x_gemini_api_key, authorization)
    
    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Gemini API Key is missing. Provide it via API Headers or configure it in the server's environment variables."
        )
        
    try:
        # Convert Pydantic chat message history to standard format
        history_list = []
        for msg in payload.history:
            history_list.append({
                "role": msg.role,
                "content": msg.content
            })
            
        # Execute the RAG LangGraph pipeline
        result = run_rag_pipeline(
            query=payload.query,
            history=history_list,
            api_key=api_key
        )
        
        return ChatResponse(
            answer=result["answer"],
            citations=result["citations"]
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error executing chat pipeline: {str(e)}"
        )

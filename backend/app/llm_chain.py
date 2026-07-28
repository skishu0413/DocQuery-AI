from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, START, END
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from backend.app.config import settings
from backend.app.vector_store import VectorStoreManager
import re

# Define the State for our RAG graph
class RAGState(TypedDict):
    query: str
    history: List[Dict[str, str]] # [{'role': 'user'|'assistant', 'content': str}]
    context: List[Dict[str, Any]]  # Chunks retrieved from VectorStore
    answer: str
    citations: List[Dict[str, Any]] # Extracted citations matching the answer
    api_key: str

def retrieve_docs(state: RAGState) -> Dict[str, Any]:
    """Node: Retrieve relevant documents from ChromaDB."""
    query = state["query"]
    api_key = state.get("api_key") or settings.GEMINI_API_KEY
    
    # Initialize vector store
    vstore = VectorStoreManager(api_key=api_key)
    
    # Get indexed files list. If no files, we skip retrieval.
    indexed_files = vstore.get_indexed_files()
    if not indexed_files:
        return {"context": []}
        
    # Search for top-4 similar chunks
    results = vstore.query_similarity(query, k=4)
    return {"context": results}

def generate_answer(state: RAGState) -> Dict[str, Any]:
    """Node: Generate answer using Gemini with retrieved context and history."""
    query = state["query"]
    history = state.get("history", [])
    context = state.get("context", [])
    api_key = state.get("api_key") or settings.GEMINI_API_KEY
    
    if not api_key:
        return {
            "answer": "Error: GEMINI_API_KEY is not set. Please set it in your environment or .env file.",
            "citations": []
        }
        
    try:
        llm = ChatGoogleGenerativeAI(
            model="gemini-3.5-flash",
            google_api_key=api_key,
            temperature=0.2
        )
    except Exception as e:
        return {
            "answer": f"Error initializing LLM: {str(e)}",
            "citations": []
        }
        
    # Build System Prompt with context
    context_str = ""
    if context:
        for idx, doc in enumerate(context, start=1):
            page_info = f", Page {doc['page']}" if doc['page'] else ""
            context_str += f"[{idx}] Source: {doc['source']}{page_info}\nContent: {doc['text']}\n\n"
    
    system_prompt = (
        "You are DocQuery-AI, a professional and highly accurate document search assistant.\n"
        "Your task is to answer the user's question using ONLY the retrieved context below. "
        "For every statement or fact you write that is taken from the context, you MUST cite the source "
        "using the corresponding index in brackets (e.g., [1], [2], etc.).\n"
        "Do not cite sources that are not in the context list. If multiple sources support a point, cite all (e.g. [1][2]).\n"
        "If the context does not contain enough information to answer, state politely: "
        "\"I cannot find the answer to that in the uploaded documents.\" and do not make up an answer.\n\n"
        f"--- RETRIEVED CONTEXT ---\n{context_str or 'No documents uploaded yet.'}\n"
        "--- END RETRIEVED CONTEXT ---"
    )
    
    # Assemble chat messages
    messages = [SystemMessage(content=system_prompt)]
    
    # Add history
    for msg in history:
        if msg["role"] == "user":
            messages.append(HumanMessage(content=msg["content"]))
        elif msg["role"] == "assistant":
            messages.append(AIMessage(content=msg["content"]))
            
    # Add current query
    messages.append(HumanMessage(content=query))
    
    try:
        response = llm.invoke(messages)
        answer_content = response.content
        
        # Robustly convert response content to string if it is returned as a list
        if isinstance(answer_content, list):
            text_parts = []
            for part in answer_content:
                if isinstance(part, str):
                    text_parts.append(part)
                elif isinstance(part, dict) and "text" in part:
                    text_parts.append(part["text"])
            answer_text = "".join(text_parts)
        else:
            answer_text = str(answer_content)
        
        # Parse citations from the answer text
        # Find all brackets containing digits, e.g. [1], [2]
        citation_indices = re.findall(r'\[(\d+)\]', answer_text)
        
        # Deduplicate indices and map to the corresponding context items
        unique_indices = sorted(list(set(int(idx) for idx in citation_indices)))
        
        citations = []
        for idx in unique_indices:
            # Shift back to 0-based indexing
            context_idx = idx - 1
            if 0 <= context_idx < len(context):
                doc = context[context_idx]
                citations.append({
                    "id": idx,
                    "source": doc["source"],
                    "page": doc["page"],
                    "chunk_index": doc["chunk_index"],
                    "text": doc["text"]
                })
                
        return {
            "answer": answer_text,
            "citations": citations
        }
    except Exception as e:
        return {
            "answer": f"Error during generation: {str(e)}",
            "citations": []
        }

def route_search(state: RAGState) -> str:
    """Conditional Edge: Route query. If context has files, we retrieve; otherwise generate directly."""
    api_key = state.get("api_key") or settings.GEMINI_API_KEY
    vstore = VectorStoreManager(api_key=api_key)
    
    try:
        files = vstore.get_indexed_files()
        if not files:
            return "skip_retrieval"
        return "retrieve"
    except Exception:
        return "skip_retrieval"

# Build the LangGraph Workflow
workflow = StateGraph(RAGState)

# Add Nodes
workflow.add_node("retrieve", retrieve_docs)
workflow.add_node("generate", generate_answer)

# Set conditional entrypoint
workflow.add_conditional_edges(
    START,
    route_search,
    {
        "retrieve": "retrieve",
        "skip_retrieval": "generate"
    }
)

# Connect edges
workflow.add_edge("retrieve", "generate")
workflow.add_edge("generate", END)

# Compile Graph
rag_agent = workflow.compile()

def run_rag_pipeline(query: str, history: List[Dict[str, str]] = [], api_key: str | None = None) -> Dict[str, Any]:
    """
    Executes the LangGraph RAG pipeline.
    Returns:
    {
        "answer": str,
        "citations": [{"source": str, "page": int, "chunk_index": int, "text": str}]
    }
    """
    inputs = {
        "query": query,
        "history": history,
        "api_key": api_key or "",
        "context": [],
        "answer": "",
        "citations": []
    }
    
    outputs = rag_agent.invoke(inputs)
    return {
        "answer": outputs.get("answer", ""),
        "citations": outputs.get("citations", [])
    }

"""
engine_langgraph.py — VERSION FINALE
GraphState mis à jour avec les champs multi-maps/multi-docs
"""
from typing import List, Dict, TypedDict, Annotated, Optional

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages

from config import settings
from rag.nodes.router    import route_question_node
from rag.nodes.retrieval import retrieve_context_node
from rag.nodes.generation import generate_response_node
from rag.nodes.maps      import maps_search_node
from rag.nodes.documents import documents_search_node
from rag.nodes.hybrid    import hybrid_node


class GraphState(TypedDict):
    messages:            Annotated[list, add_messages]
    question:            str
    detected_language:   str
    route:               str
    # RAG
    context:             str
    retrieved_docs:      List[Document]
    matched_question:    Optional[str]
    similarity:          float
    final_response:      str
    # Maps
    place_type:          str
    city:                str
    maps_results:        List[Dict]
    maps_response:       str
    # Documents
    documents_results:   List[Dict]
    documents_response:  str
    # Hybride
    hybrid_done:         bool
    # ✅ NOUVEAU : multi-maps et multi-docs
    all_place_types:     List[str]
    all_cities:          List[str]
    multi_maps:          bool
    multi_docs:          bool


def _after_router(state: Dict) -> str:
    route = state.get("route", "rag")
    if route == "rag":       return "retrieve"
    if route == "maps":      return "maps"
    if route == "documents": return "documents"
    return "hybrid"


def _after_hybrid(state: Dict) -> str:
    if state.get("hybrid_done"):
        return END
    return "retrieve"


class LangGraphRAGEngine:

    def __init__(self):
        print("🔧 Initialisation LangGraph RAG Engine v4 (Multi-routes)...")

        self.llm = ChatGoogleGenerativeAI(
            model="models/gemini-2.5-flash",
            google_api_key=settings.GOOGLE_API_KEY,
            temperature=0.3,
            convert_system_message_to_human=True
        )
        self.embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True}
        )
        self.vectorstore = None
        self._initialize_vectorstore()
        self.graph = self._build_graph()
        print("✅ LangGraph RAG Engine v4 prêt!")

    def _initialize_vectorstore(self):
        try:
            from database import SessionLocal
            from sqlalchemy import text
            db = SessionLocal()
            result = db.execute(text("""
                SELECT question, GROUP_CONCAT(etape ORDER BY id SEPARATOR '\n') as steps
                FROM procedures GROUP BY question ORDER BY question
            """))
            procedures = result.fetchall()
            db.close()

            if not procedures:
                documents = [Document(page_content="Bienvenue sur iDaraty.",
                                      metadata={"source": "default", "question": "Bienvenue"})]
            else:
                documents = []
                for question, steps in procedures:
                    if question and steps:
                        steps_list = steps.split("\n")
                        numbered = "\n".join(
                            f"Étape {i+1}: {s.strip()}"
                            for i, s in enumerate(steps_list) if s.strip()
                        )
                        content = (f"PROCÉDURE: {question}\n\n{numbered}\n\n"
                                   "Cette procédure fait partie de l'e-administration tunisienne iDaraty.")
                        documents.append(Document(
                            page_content=content,
                            metadata={"question": question, "source": "procedures",
                                      "num_steps": len(steps_list)}
                        ))

            splitter = RecursiveCharacterTextSplitter(chunk_size=3000, chunk_overlap=500)
            splits = splitter.split_documents(documents)
            self.vectorstore = Chroma.from_documents(
                documents=splits, embedding=self.embeddings,
                persist_directory="./chroma_db_langgraph"
            )
            print(f"✅ Vector store : {len(splits)} chunks")
        except Exception as e:
            print(f"❌ Erreur vectorstore: {e}")
            self.vectorstore = Chroma(embedding_function=self.embeddings,
                                      persist_directory="./chroma_db_langgraph")

    def _build_graph(self) -> StateGraph:
        retrieve = retrieve_context_node(self.vectorstore)
        generate = generate_response_node(self.llm)

        workflow = StateGraph(GraphState)
        workflow.add_node("router",    route_question_node)
        workflow.add_node("retrieve",  retrieve)
        workflow.add_node("generate",  generate)
        workflow.add_node("maps",      maps_search_node)
        workflow.add_node("documents", documents_search_node)
        workflow.add_node("hybrid",    hybrid_node)

        workflow.set_entry_point("router")
        workflow.add_conditional_edges("router", _after_router,
            {"retrieve": "retrieve", "maps": "maps",
             "documents": "documents", "hybrid": "hybrid"})
        workflow.add_conditional_edges("hybrid", _after_hybrid,
            {"retrieve": "retrieve", END: END})
        workflow.add_edge("maps",      END)
        workflow.add_edge("documents", END)
        workflow.add_edge("retrieve",  "generate")
        workflow.add_edge("generate",  END)

        print("✅ Graphe compilé v4 — Flux: router → [rag|maps|docs|hybrid(rag+docs|rag+maps|docs+maps|full)]")
        return workflow.compile()

    def ask(self, question: str, conversation_history: List[Dict] = None) -> Dict:
        try:
            messages = []
            if conversation_history:
                for msg in conversation_history:
                    if msg["role"] == "user":
                        messages.append(HumanMessage(content=msg["content"]))
                    elif msg["role"] == "assistant":
                        messages.append(AIMessage(content=msg["content"]))
            messages.append(HumanMessage(content=question))

            initial_state = {
                "messages": messages, "question": question,
                "detected_language": "fr", "route": "",
                "context": "", "retrieved_docs": [],
                "matched_question": None, "similarity": 0.0,
                "final_response": "", "place_type": "", "city": "",
                "maps_results": [], "maps_response": "",
                "documents_results": [], "documents_response": "",
                "hybrid_done": False,
                # ✅ NOUVEAU
                "all_place_types": [], "all_cities": [],
                "multi_maps": False, "multi_docs": False,
            }

            final_state = self.graph.invoke(initial_state)
            route = final_state.get("route", "rag")
            documents_results = final_state.get("documents_results", [])
            maps_results      = final_state.get("maps_results", [])

            if route == "documents":
                return {"response": final_state.get("documents_response", ""),
                        "route": "documents", "matched_question": None, "similarity": 1.0,
                        "sources": [], "documents": documents_results, "maps_results": [],
                        "place_type": "", "city": ""}

            if route == "maps":
                return {"response": final_state.get("maps_response", ""),
                        "route": "maps", "matched_question": None, "similarity": 1.0,
                        "sources": [], "documents": [], "maps_results": maps_results,
                        "place_type": final_state.get("place_type", ""),
                        "city": final_state.get("city", "")}

            # Toutes les autres routes (rag, hybrides)
            return {"response": final_state.get("final_response", ""),
                    "route": route,
                    "matched_question": final_state.get("matched_question"),
                    "similarity": final_state.get("similarity", 0.0),
                    "sources": [d.page_content[:300] for d in final_state.get("retrieved_docs", [])[:2]],
                    "documents": documents_results,
                    "maps_results": maps_results,
                    "place_type": final_state.get("place_type", ""),
                    "city": final_state.get("city", "")}

        except Exception as e:
            print(f"❌ Erreur LangGraph: {e}")
            import traceback; traceback.print_exc()
            return {"response": "Désolé, une erreur est survenue. Reformulez votre question.",
                    "route": "error", "matched_question": None, "similarity": 0.0,
                    "sources": [], "documents": [], "maps_results": [],
                    "place_type": "", "city": ""}


if __name__ != "__main__":
    try:
        langgraph_rag_engine = LangGraphRAGEngine()
    except Exception as e:
        print(f"❌ Erreur: {e}")
        langgraph_rag_engine = None
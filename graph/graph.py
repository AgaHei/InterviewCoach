"""
Graphe LangGraph — InterviewCoach
───────────────────────────────────
Acte 1 : ingest → analyze
Acte 2 : route → ask → collect → should_continue (loop)
Acte 3 : feedback → reformulation → END
"""
from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver

from graph.state import InterviewState
from graph.nodes.ingest import ingest_documents
from graph.nodes.analyze import analyze_profile
from graph.nodes.router import route_question
from graph.nodes.questions import ask_technical, ask_behavioral, ask_situational
from graph.nodes.collect import collect_answer
from graph.nodes.feedback import generate_feedback, generate_reformulation


# ── Edge conditionnelle : continuer ou terminer ────────────────────────────

def should_continue(
    state: InterviewState,
) -> Literal["route_question", "generate_feedback"]:
    """
    Décide si la session continue ou passe en Acte 3.
    Critères d'arrêt (par priorité) :
      1. session_active = False  (utilisateur clique "Terminer")
      2. turn_count >= max_turns
      3. Sécurité anti-boucle (> 20 tours)
    """
    if not state.get("session_active", True):
        return "generate_feedback"
    if state.get("turn_count", 0) >= state.get("max_turns", 8):
        return "generate_feedback"
    if state.get("turn_count", 0) > 20:
        return "generate_feedback"
    return "route_question"


# ── Edge conditionnelle : type de question ────────────────────────────────

def dispatch_question(
    state: InterviewState,
) -> Literal["ask_technical", "ask_behavioral", "ask_situational"]:
    """Redirige vers le nœud de question selon le type choisi par le router."""
    q_type = state.get("question_type", "technical")
    mapping = {
        "technical": "ask_technical",
        "behavioral": "ask_behavioral",
        "situational": "ask_situational",
    }
    return mapping.get(q_type, "ask_technical")


# ── Construction du graphe ─────────────────────────────────────────────────

def build_graph() -> StateGraph:
    g = StateGraph(InterviewState)

    # Acte 1
    g.add_node("ingest_documents", ingest_documents)
    g.add_node("analyze_profile", analyze_profile)

    # Acte 2
    g.add_node("route_question", route_question)
    g.add_node("ask_technical", ask_technical)
    g.add_node("ask_behavioral", ask_behavioral)
    g.add_node("ask_situational", ask_situational)
    g.add_node("collect_answer", collect_answer)

    # Acte 3
    g.add_node("generate_feedback", generate_feedback)
    g.add_node("generate_reformulation", generate_reformulation)

    # ── Edges fixes ──
    g.add_edge(START, "ingest_documents")
    g.add_edge("ingest_documents", "analyze_profile")
    g.add_edge("analyze_profile", "route_question")

    g.add_edge("ask_technical", "collect_answer")
    g.add_edge("ask_behavioral", "collect_answer")
    g.add_edge("ask_situational", "collect_answer")

    g.add_edge("generate_feedback", "generate_reformulation")
    g.add_edge("generate_reformulation", END)

    # ── Edges conditionnelles ──
    g.add_conditional_edges(
        "route_question",
        dispatch_question,
        {
            "ask_technical": "ask_technical",
            "ask_behavioral": "ask_behavioral",
            "ask_situational": "ask_situational",
        },
    )
    g.add_conditional_edges(
        "collect_answer",
        should_continue,
        {
            "route_question": "route_question",
            "generate_feedback": "generate_feedback",
        },
    )

    return g.compile(
        checkpointer=MemorySaver(),
        interrupt_before=["collect_answer"],
    )


# Singleton compilé — importé par app.py et les tests
interview_graph = build_graph()

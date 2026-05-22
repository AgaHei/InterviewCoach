"""
Nœud collect_answer
────────────────────
Reçoit la réponse de l'utilisateur depuis Streamlit,
l'ajoute à l'historique, incrémente le compteur de tours.

Ce nœud est "passif" : pas d'appel LLM.
Il est le point de jonction entre l'UI et le graphe.

Pattern d'utilisation depuis Streamlit :
    # L'utilisateur soumet sa réponse dans l'UI
    # Streamlit appelle graph.update_state() pour injecter la réponse
    # puis graph.stream() reprend depuis collect_answer
"""
from langchain_core.messages import HumanMessage
from graph.state import InterviewState


def collect_answer(state: InterviewState) -> dict:
    """
    Nœud LangGraph : enregistre la réponse du candidat.

    La réponse est déjà dans state["last_answer"] — injectée par
    Streamlit via st.session_state avant de reprendre le stream.
    Ce nœud la formate en HumanMessage et incrémente turn_count.
    """
    answer = state.get("last_answer", "").strip()

    if not answer:
        # Garde-fou : réponse vide → on la marque mais on continue
        answer = "[Réponse vide]"

    return {
        "messages": [HumanMessage(content=answer)],
        "turn_count": state.get("turn_count", 0) + 1,
        "last_answer": answer,
    }


def inject_user_answer(answer: str) -> dict:
    """
    Helper appelé depuis ui/act2.py pour préparer l'état
    avant de reprendre le graphe.

    Usage :
        partial_state = inject_user_answer(user_input)
        graph.update_state(config, partial_state, as_node="collect_answer")
    """
    return {
        "last_answer": answer.strip(),
        "session_active": True,
    }


def end_session() -> dict:
    """
    Helper appelé depuis ui/act2.py quand l'utilisateur
    clique sur "Terminer l'entretien".
    Déclenche should_continue → generate_feedback.
    """
    return {"session_active": False}

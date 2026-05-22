"""
Nœuds de questions — Acte 2
─────────────────────────────
ask_technical / ask_behavioral / ask_situational
Chacun appelle Mistral avec un system prompt spécifique
et ajoute la question à l'historique des messages.
"""
from langchain_core.messages import AIMessage
from graph.state import InterviewState
from core.mistral_client import chat_history
from core.prompts import (
    RECRUITER_BASE,
    TECHNICAL_INSTRUCTION,
    BEHAVIORAL_INSTRUCTION,
    SITUATIONAL_INSTRUCTION,
)


def _build_recruiter_context(state: InterviewState) -> str:
    """Construit le contexte recruteur à partir des profils analysés."""
    job = state.get("job_profile") or {}
    candidate = state.get("candidate_profile") or {}

    role = job.get("role", "ce poste")
    company = job.get("company", "l'entreprise")
    skills = ", ".join(job.get("required_skills", [])[:5])
    strengths = ", ".join(candidate.get("strengths", [])[:3])
    gaps = ", ".join(candidate.get("gaps", [])[:2])
    projects = ", ".join(candidate.get("key_projects", [])[:3])
    level = candidate.get("experience_level", "mid")

    return (
        f"Poste : {role} chez {company}.\n"
        f"Compétences requises : {skills}.\n"
        f"Points forts du candidat : {strengths}.\n"
        f"Lacunes identifiées : {gaps}.\n"
        f"Projets clés : {projects}.\n"
        f"Niveau : {level}.\n"
        f"Tours écoulés : {state.get('turn_count', 0)} / {state.get('max_turns', 8)}."
    )


def _messages_to_dicts(messages: list) -> list[dict]:
    """Convertit les messages LangGraph en format dict pour Mistral."""
    result = []
    for m in messages:
        if hasattr(m, "type"):
            role = "assistant" if m.type == "ai" else "user"
            result.append({"role": role, "content": m.content})
        elif isinstance(m, dict):
            result.append(m)
    return result


def _ask_question(state: InterviewState, instruction: str) -> dict:
    """Helper commun aux trois nœuds de questions."""
    context = _build_recruiter_context(state)
    system = f"{RECRUITER_BASE}\n\n{instruction}\n\nContexte :\n{context}"
    history = _messages_to_dicts(state.get("messages", []))

    if not history:
        user_prompt = "Commencez l'entretien avec votre première question."
    else:
        user_prompt = "Posez la prochaine question."

    question = chat_history(
        system=system,
        messages=history + [{"role": "user", "content": user_prompt}],
        temperature=0.7,
    )

    return {"messages": [AIMessage(content=question)]}


def ask_technical(state: InterviewState) -> dict:
    """Pose une question technique contextualisée au poste et au CV."""
    return _ask_question(state, TECHNICAL_INSTRUCTION)


def ask_behavioral(state: InterviewState) -> dict:
    """Pose une question comportementale guidant vers une réponse STAR."""
    return _ask_question(state, BEHAVIORAL_INSTRUCTION)


def ask_situational(state: InterviewState) -> dict:
    """Pose une question situationnelle avec scénario hypothétique."""
    return _ask_question(state, SITUATIONAL_INSTRUCTION)

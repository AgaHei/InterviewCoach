"""
Nœuds de feedback — Acte 3
───────────────────────────
generate_feedback : évalue la dernière réponse (scores + commentaires)
generate_reformulation : propose une version améliorée
build_final_report : synthèse de session (appelé en fin de session)
"""
from graph.state import InterviewState, FeedbackEntry
from core.mistral_client import chat_json
from core.prompts import FEEDBACK_SYSTEM, FINAL_REPORT_SYSTEM


def _get_last_question(state: InterviewState) -> str:
    """Récupère la dernière question posée par l'agent dans l'historique."""
    messages = state.get("messages", [])
    # Parcourt en sens inverse pour trouver le dernier message AI
    for msg in reversed(messages):
        is_ai = (hasattr(msg, "type") and msg.type == "ai") or \
                (isinstance(msg, dict) and msg.get("role") == "assistant")
        if is_ai:
            content = msg.content if hasattr(msg, "content") else msg.get("content", "")
            # Exclure la réponse du candidat elle-même
            answer = state.get("last_answer", "")
            if content != answer:
                return content
    return "Question non retrouvée"


def generate_feedback(state: InterviewState) -> dict:
    """
    Nœud LangGraph : évalue la réponse du candidat sur 3 axes.
    Déclenché après chaque réponse (mode immédiat) ou en fin de session.
    """
    last_question = _get_last_question(state)
    last_answer = state.get("last_answer", "")
    question_type = state.get("question_type", "technical")

    job = state.get("job_profile") or {}
    candidate = state.get("candidate_profile") or {}
    role = job.get("role", "ce poste")

    type_labels = {
        "technical": "technique",
        "behavioral": "comportementale (méthode STAR)",
        "situational": "situationnelle",
    }

    user_prompt = (
        f"Poste : {role} chez {job.get('company', '?')}\n"
        f"Niveau candidat : {candidate.get('experience_level', 'mid')}\n"
        f"Type de question : {type_labels.get(question_type, question_type)}\n"
        f"Question posée : {last_question}\n"
        f"Réponse du candidat : {last_answer}\n\n"
        "Évalue cette réponse uniquement sur son contenu."
    )

    raw = chat_json(system=FEEDBACK_SYSTEM, user=user_prompt, temperature=0.2)

    # Normalise les scores entre 1 et 5
    scores = raw.get("scores", {})
    for key in ("pertinence", "structure", "completude"):
        val = scores.get(key, 3)
        scores[key] = max(1, min(5, int(val)))

    entry = FeedbackEntry(
        turn=state.get("turn_count", 0),
        question=last_question,
        question_type=question_type,
        answer=last_answer,
        scores=scores,
        strengths=raw.get("strengths", ""),
        improvements=raw.get("improvements", ""),
        reformulation=raw.get("reformulation"),
    )

    history = list(state.get("feedback_history", []))
    history.append(entry)

    return {"feedback_history": history}


def generate_reformulation(state: InterviewState) -> dict:
    """
    Nœud LangGraph : construit le rapport final de session.
    Appelé une seule fois en fin de session après generate_feedback.
    """
    feedback_history = state.get("feedback_history", [])

    if not feedback_history:
        return {"final_report": None}

    # Synthèse du contenu pour le prompt
    session_summary = []
    for i, entry in enumerate(feedback_history, 1):
        scores = entry.get("scores", {})
        avg = sum(scores.values()) / len(scores) if scores else 0
        session_summary.append(
            f"Q{i} ({entry.get('question_type', '?')}) — "
            f"score moyen {avg:.1f}/5 — "
            f"lacunes : {entry.get('improvements', 'aucune')[:80]}"
        )

    job = state.get("job_profile") or {}
    candidate = state.get("candidate_profile") or {}

    user_prompt = (
        f"Poste : {job.get('role', '?')} chez {job.get('company', '?')}\n"
        f"Niveau candidat : {candidate.get('experience_level', 'mid')}\n"
        f"Nombre de questions : {len(feedback_history)}\n\n"
        f"Résumé par question :\n" + "\n".join(session_summary)
    )

    raw = chat_json(system=FINAL_REPORT_SYSTEM, user=user_prompt, temperature=0.2)

    # Calcul du score global réel (moyenne des scores individuels)
    all_scores = []
    scores_by_type: dict[str, list] = {
        "technical": [], "behavioral": [], "situational": []
    }
    for entry in feedback_history:
        s = entry.get("scores", {})
        if s:
            avg = sum(s.values()) / len(s)
            all_scores.append(avg)
            qtype = entry.get("question_type", "technical")
            if qtype in scores_by_type:
                scores_by_type[qtype].append(avg)

    computed_overall = round(sum(all_scores) / len(all_scores), 1) if all_scores else 0
    computed_by_type = {
        k: round(sum(v) / len(v), 1) if v else None
        for k, v in scores_by_type.items()
    }

    final_report = {
        **raw,
        "overall_score": computed_overall,
        "scores_by_type": computed_by_type,
        "total_questions": len(feedback_history),
    }

    return {"final_report": final_report}

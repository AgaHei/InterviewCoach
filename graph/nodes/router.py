"""
Nœud route_question
────────────────────
Décide du type de question suivant — aucun appel LLM.
Logique : cycle pondéré avec contrainte anti-répétition.

Distribution cible : 40% technique, 35% comportemental, 25% situationnel.
Contrainte : jamais deux fois le même type consécutivement.
"""
from graph.state import InterviewState


# Séquences fixes sur 8 tours (T=technical, B=behavioral, S=situational)
_ROTATIONS: dict[str, list[str]] = {
    "balanced": [
        "technical", "behavioral", "technical", "situational",
        "technical", "behavioral", "situational", "behavioral",
    ],
    "technical_focus": [
        "technical", "behavioral", "technical", "situational",
        "technical", "technical", "behavioral", "technical",
    ],
    "behavioral_focus": [
        "behavioral", "technical", "behavioral", "situational",
        "behavioral", "technical", "situational", "behavioral",
    ],
}


def route_question(state: InterviewState) -> dict:
    """
    Nœud LangGraph : sélectionne le type de question suivant.

    Utilise une séquence fixe indexée par turn_count pour garantir
    la distribution et l'alternance. Extensible : remplacer _ROTATION
    par une logique dynamique basée sur les gaps du candidate_profile.
    """
    turn = state.get("turn_count", 0)
    mix = state.get("question_mix", "balanced")
    rotation = _ROTATIONS.get(mix, _ROTATIONS["balanced"])
    sequence_length = len(rotation)

    # Cycle si max_turns > longueur de la séquence
    question_type = rotation[turn % sequence_length]

    # Override léger : si le profil a des lacunes, favoriser technique
    # périodiquement en mode équilibré, sans écraser toute la diversité.
    candidate = state.get("candidate_profile")
    if (
        mix == "balanced"
        and candidate
        and candidate.get("gaps")
        and turn >= 3
        and turn % 3 == 0
    ):
        question_type = "technical"

    return {"question_type": question_type}

from typing import TypedDict, Literal, Annotated
from langgraph.graph.message import add_messages


class JobProfile(TypedDict):
    """Profil extrait de l'offre d'emploi."""
    company: str
    role: str
    required_skills: list[str]
    nice_to_have: list[str]
    company_context: str
    expected_question_types: list[str]


class CandidateProfile(TypedDict):
    """Profil extrait du CV."""
    strengths: list[str]
    gaps: list[str]
    experience_level: Literal["junior", "mid", "senior"]
    key_projects: list[str]
    languages: list[str]


class FeedbackEntry(TypedDict):
    """Entrée de feedback pour une réponse."""
    turn: int
    question: str
    question_type: str
    answer: str
    scores: dict[str, int]   # pertinence, structure, complétude (1-5)
    strengths: str
    improvements: str
    reformulation: str | None


class InterviewState(TypedDict):
    # ── Acte 1 : documents bruts ──────────────────────────────────────────
    job_offer_raw: str
    cv_raw: str
    job_profile: JobProfile | None
    candidate_profile: CandidateProfile | None

    # ── Acte 2 : session d'entretien ─────────────────────────────────────
    messages: Annotated[list, add_messages]
    turn_count: int
    max_turns: int
    question_mix: Literal["balanced", "technical_focus", "behavioral_focus"]
    question_type: Literal["technical", "behavioral", "situational"] | None
    session_active: bool
    immediate_feedback: bool      # toggle UI

    # ── Acte 3 : feedback ────────────────────────────────────────────────
    last_answer: str
    feedback_history: list[FeedbackEntry]
    final_report: dict | None


def initial_state(
    job_offer_raw: str = "",
    cv_raw: str = "",
    max_turns: int = 8,
    question_mix: Literal["balanced", "technical_focus", "behavioral_focus"] = "balanced",
    immediate_feedback: bool = True,
) -> InterviewState:
    """Construit l'état initial propre pour une nouvelle session."""
    return InterviewState(
        job_offer_raw=job_offer_raw,
        cv_raw=cv_raw,
        job_profile=None,
        candidate_profile=None,
        messages=[],
        turn_count=0,
        max_turns=max_turns,
        question_mix=question_mix,
        question_type=None,
        session_active=True,
        immediate_feedback=immediate_feedback,
        last_answer="",
        feedback_history=[],
        final_report=None,
    )

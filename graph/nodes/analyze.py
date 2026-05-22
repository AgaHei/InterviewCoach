"""
Nœud analyze_profile
─────────────────────
Appelle Mistral en parallèle sur l'offre et le CV,
construit job_profile + candidate_profile dans l'état.
"""
from graph.state import InterviewState, JobProfile, CandidateProfile
from core.mistral_client import chat_json
from core.prompts import ANALYZE_JOB_SYSTEM, ANALYZE_CV_SYSTEM


def _parse_job_profile(raw: dict) -> JobProfile:
    """Valide et normalise la réponse Mistral pour l'offre."""
    return JobProfile(
        company=raw.get("company", "Entreprise non précisée"),
        role=raw.get("role", "Poste non précisé"),
        required_skills=raw.get("required_skills", []),
        nice_to_have=raw.get("nice_to_have", []),
        company_context=raw.get("company_context", ""),
        expected_question_types=raw.get("expected_question_types", [
            "technical", "behavioral", "situational"
        ]),
    )


def _parse_candidate_profile(raw: dict) -> CandidateProfile:
    """Valide et normalise la réponse Mistral pour le CV."""
    level = raw.get("experience_level", "mid")
    if level not in ("junior", "mid", "senior"):
        level = "mid"
    return CandidateProfile(
        strengths=raw.get("strengths", []),
        gaps=raw.get("gaps", []),
        experience_level=level,
        key_projects=raw.get("key_projects", []),
        languages=raw.get("languages", []),
    )


def analyze_profile(state: InterviewState) -> dict:
    """
    Nœud LangGraph : analyse l'offre + le CV via Mistral.
    Deux appels séquentiels (MVP). Version future : asyncio.gather.
    """
    job_offer = state["job_offer_raw"]
    cv = state["cv_raw"]

    raw_job = chat_json(
        system=ANALYZE_JOB_SYSTEM,
        user=f"Offre d'emploi :\n\n{job_offer}",
    )
    job_profile = _parse_job_profile(raw_job)

    cv_context = (
        f"Poste ciblé : {job_profile['role']} chez {job_profile['company']}\n\n"
        f"CV du candidat :\n\n{cv}"
    )
    raw_cv = chat_json(
        system=ANALYZE_CV_SYSTEM,
        user=cv_context,
    )
    candidate_profile = _parse_candidate_profile(raw_cv)

    return {
        "job_profile": job_profile,
        "candidate_profile": candidate_profile,
    }

"""
Tests unitaires — Acte 1 (ingest + analyze)
Lancer avec : pytest tests/test_ingest.py -v
"""
import pytest
from graph.nodes.ingest import ingest_documents
from graph.nodes.analyze import _parse_job_profile, _parse_candidate_profile
from graph.state import initial_state


# ── ingest_documents ──────────────────────────────────────────────────────

VALID_JOB = "A" * 200   # texte suffisamment long
VALID_CV  = "B" * 200


def test_ingest_valid():
    state = initial_state(job_offer_raw=VALID_JOB, cv_raw=VALID_CV)
    result = ingest_documents(state)
    assert result["job_offer_raw"] == VALID_JOB
    assert result["cv_raw"] == VALID_CV


def test_ingest_empty_job():
    state = initial_state(job_offer_raw="", cv_raw=VALID_CV)
    with pytest.raises(ValueError, match="offre d'emploi est vide"):
        ingest_documents(state)


def test_ingest_empty_cv():
    state = initial_state(job_offer_raw=VALID_JOB, cv_raw="")
    with pytest.raises(ValueError, match="CV est vide"):
        ingest_documents(state)


def test_ingest_too_short():
    state = initial_state(job_offer_raw="court", cv_raw=VALID_CV)
    with pytest.raises(ValueError, match="trop courte"):
        ingest_documents(state)


def test_ingest_truncates_long_text():
    long_text = "X" * 20_000
    state = initial_state(job_offer_raw=long_text, cv_raw=VALID_CV)
    result = ingest_documents(state)
    assert len(result["job_offer_raw"]) == 15_000


# ── _parse_job_profile ────────────────────────────────────────────────────

def test_parse_job_profile_complete():
    raw = {
        "company": "Wavestone",
        "role": "AI Consultant",
        "required_skills": ["Python", "LLM", "RAG"],
        "nice_to_have": ["LangGraph"],
        "company_context": "Conseil en stratégie et digital",
        "expected_question_types": ["technical", "behavioral"],
    }
    profile = _parse_job_profile(raw)
    assert profile["company"] == "Wavestone"
    assert "Python" in profile["required_skills"]


def test_parse_job_profile_missing_fields():
    profile = _parse_job_profile({})
    assert profile["company"] == "Entreprise non précisée"
    assert profile["expected_question_types"] == ["technical", "behavioral", "situational"]


# ── _parse_candidate_profile ──────────────────────────────────────────────

def test_parse_candidate_profile_level_validation():
    raw = {"experience_level": "expert"}  # valeur invalide
    profile = _parse_candidate_profile(raw)
    assert profile["experience_level"] == "mid"  # fallback


def test_parse_candidate_profile_senior():
    raw = {
        "strengths": ["LLM", "MLOps"],
        "gaps": ["Gestion d'équipe"],
        "experience_level": "senior",
        "key_projects": ["AI Act Navigator", "IntraLingo"],
        "languages": ["French", "English", "Polish"],
    }
    profile = _parse_candidate_profile(raw)
    assert profile["experience_level"] == "senior"
    assert len(profile["key_projects"]) == 2

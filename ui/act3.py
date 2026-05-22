"""
ui/act3.py — Acte 3 : rapport final
"""
import streamlit as st
import plotly.graph_objects as go


def _radar_chart(scores_by_type: dict, overall: float) -> go.Figure:
    """Génère un radar chart Plotly pour les scores par type de question."""
    labels = {
        "technical":   "Technique",
        "behavioral":  "Comportemental",
        "situational": "Situationnel",
    }
    categories = list(labels.values())
    values = [scores_by_type.get(k) or 0 for k in labels]
    # Fermer le polygone
    categories_closed = categories + [categories[0]]
    values_closed = values + [values[0]]

    fig = go.Figure()
    fig.add_trace(go.Scatterpolar(
        r=values_closed,
        theta=categories_closed,
        fill="toself",
        fillcolor="rgba(83, 74, 183, 0.15)",
        line=dict(color="#534AB7", width=2),
        name="Score",
    ))
    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 5], tickvals=[1, 2, 3, 4, 5]),
            bgcolor="rgba(0,0,0,0)",
        ),
        showlegend=False,
        margin=dict(t=30, b=30, l=30, r=30),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=300,
    )
    return fig


def render_act3(final_report: dict, feedback_history: list) -> None:
    """Affiche le rapport de fin de session."""
    if not final_report:
        st.warning("Rapport non disponible.")
        return

    st.markdown("## 📊 Rapport de session")

    # Score global
    overall = final_report.get("overall_score", 0)
    color = "🟢" if overall >= 4 else "🟡" if overall >= 3 else "🔴"
    st.metric("Score global", f"{color} {overall} / 5")

    st.markdown(final_report.get("summary", ""))

    st.divider()

    # Radar chart
    scores_by_type = final_report.get("scores_by_type", {})
    if any(v is not None for v in scores_by_type.values()):
        st.markdown("### Scores par type de question")
        fig = _radar_chart(scores_by_type, overall)
        st.plotly_chart(fig, use_container_width=True)

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### ✅ Points forts")
        for strength in final_report.get("top_strengths", []):
            st.markdown(f"- {strength}")

    with col2:
        st.markdown("### 🎯 Axes de progrès")
        for improvement in final_report.get("priority_improvements", []):
            st.markdown(f"- {improvement}")

    st.divider()

    st.markdown("### 📋 Prochaines étapes recommandées")
    for i, step in enumerate(final_report.get("next_steps", []), 1):
        st.markdown(f"**{i}.** {step}")

    st.divider()

    # Détail par question
    with st.expander("📝 Détail question par question"):
        for i, entry in enumerate(feedback_history, 1):
            scores = entry.get("scores", {})
            avg = sum(scores.values()) / len(scores) if scores else 0
            q_type = entry.get("question_type", "?")
            st.markdown(f"**Q{i}** · _{q_type}_ · score moyen : **{avg:.1f}/5**")
            st.caption(entry.get("question", "")[:120] + "…")
            if entry.get("improvements"):
                st.caption(f"⚠️ {entry['improvements'][:100]}")
            st.divider()

    # Bouton restart
    if st.button("🔄 Nouvelle session", type="primary", use_container_width=True):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()

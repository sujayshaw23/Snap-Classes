from html import escape
import streamlit as st

from src.database.db import record_attendance_log, update_student_voice_embedding
from src.pipelines.voice_pipeline import get_voice_embedding, identify_speaker


def _has_embedding(emb) -> bool:
    """Safe check that works for None, lists, and NumPy arrays."""
    return emb is not None and len(emb) > 0


def _apply_voice_modal_css() -> None:
    st.markdown(
        """
        <style>
            [data-testid="stDialog"] div[role="dialog"] {
                background-color: #FFFFFF !important;
                border-radius: 22px !important;
                padding: 1.4rem 1.6rem !important;
                box-shadow: 0 24px 60px rgba(15, 27, 92, 0.18) !important;
                max-width: 95vw !important;
            }
            [data-testid="stDialog"] div[role="dialog"] h2,
            [data-testid="stDialog"] div[role="dialog"] h3 {
                font-family: 'Outfit', sans-serif !important;
                color: #0F1B5C !important;
            }
            [data-testid="stDialog"] div[role="dialog"] button[aria-label="Close"] {
                background: #F1F5F9 !important;
                color: #334155 !important;
                border-radius: 9999px !important;
                padding: 4px !important;
            }
            .voice-subject-card {
                background: #F8FAFC;
                border: 1px solid #E2E8F0;
                border-left: 6px solid #5865F2;
                border-radius: 14px;
                padding: 12px 14px;
                margin-bottom: 12px;
            }
            .voice-subject-title {
                color: #0F1B5C;
                font-size: 1.05rem;
                font-weight: 700;
                margin: 0 0 4px 0;
            }
            .voice-subject-meta {
                color: #64748B;
                font-size: 0.85rem;
                margin: 0;
            }
            .voice-code-pill {
                background: #E0E3FF;
                color: #5865F2;
                padding: 2px 8px;
                border-radius: 6px;
                font-weight: 600;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.dialog("Voice Attendance", width="medium")
def voice_attendance_dialog(student: dict, subject: dict) -> None:
    """Modal enabling a student to enroll voice (if needed) and mark attendance by voice."""
    _apply_voice_modal_css()

    # Always use the latest student data (voice embedding may have just been saved)
    student = st.session_state.get("student_data", student)

    student_id = student.get("student_id")
    student_name = student.get("name") or "Student"
    sub_key = f"{subject.get('subject_id', '')}_{subject.get('subject_code', '')}"

    st.markdown(
        f"""
        <div class="voice-subject-card">
            <p class="voice-subject-title">{escape(str(subject.get('name', '')))}</p>
            <p class="voice-subject-meta">
                Code: <span class="voice-code-pill">{escape(str(subject.get('subject_code', '')))}</span>
                &nbsp;|&nbsp; Section: <b>{escape(str(subject.get('section', '-')))}</b>
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    stored_embedding = student.get("voice_embedding")

    if not _has_embedding(stored_embedding):
        st.info(
            "You haven't enrolled your voice profile yet. "
            "Record a short phrase once so we can verify your voice for attendance."
        )
        enroll_audio = st.audio_input(
            f"Say: 'I am present. My name is {student_name}.'",
            key=f"voice_enroll_first_{sub_key}",
        )
        if st.button(
            "Enroll Voice & Continue",
            type="primary",
            width="stretch",
            icon=":material/graphic_eq:",
            key=f"voice_enroll_save_btn_{sub_key}",
        ):
            if not enroll_audio:
                st.warning("Please record your voice first.")
            else:
                with st.spinner("Creating your voice profile..."):
                    new_emb = get_voice_embedding(enroll_audio.getvalue())
                    if not _has_embedding(new_emb):
                        st.error("Could not extract a voice signature. Please record clearly and try again.")
                    else:
                        try:
                            update_student_voice_embedding(student_id, new_emb)
                            st.session_state["student_data"]["voice_embedding"] = new_emb
                        except Exception as exc:
                            st.error(f"Could not save voice profile: {exc}")
                        else:
                            # Rerun the dialog so the "Verify & Mark Attendance" section appears
                            st.rerun(scope="fragment")
    else:
        st.write("Record a short phrase to verify your identity and mark attendance:")
        att_audio = st.audio_input(
            f"Say: 'I am present. My name is {student_name}.'",
            key=f"voice_checkin_{sub_key}",
        )
        if st.button(
            "Verify & Mark Attendance",
            type="primary",
            width="stretch",
            icon=":material/mic:",
            key=f"voice_verify_submit_{sub_key}",
        ):
            if not att_audio:
                st.warning("Please record your voice before submitting.")
            else:
                with st.spinner("Verifying your voice..."):
                    live_emb = get_voice_embedding(att_audio.getvalue())
                    if not _has_embedding(live_emb):
                        st.error("Could not process audio. Please try recording again.")
                    else:
                        matched_id, score = identify_speaker(
                            live_emb, {student_id: stored_embedding}, threshold=0.65
                        )
                        if matched_id == student_id:
                            try:
                                record_attendance_log(student_id, subject)
                            except Exception as exc:
                                st.error(f"Voice matched, but failed to save attendance: {exc}")
                            else:
                                st.session_state["join_feedback"] = (
                                    "success",
                                    f"Voice verified ({score:.0%} match)! Attendance marked for "
                                    f"{subject['name']} ({subject['subject_code']}).",
                                )
                                st.rerun()
                        else:
                            st.error(
                                f"Voice did not match your enrolled profile (match score: {score:.2f}). "
                                "Please speak clearly in a quiet environment and try again."
                            )

        with st.expander("Update / Re-enroll Voice Profile"):
            re_audio = st.audio_input(
                "Record a new voice sample",
                key=f"voice_reenroll_{sub_key}",
            )
            if st.button(
                "Update Voice Profile",
                type="tertiary",
                width="stretch",
                key=f"voice_reenroll_btn_{sub_key}",
            ):
                if not re_audio:
                    st.warning("Please record a new voice sample first.")
                else:
                    with st.spinner("Updating voice profile..."):
                        new_emb = get_voice_embedding(re_audio.getvalue())
                        if not _has_embedding(new_emb):
                            st.error("Could not process audio. Please try again.")
                        else:
                            try:
                                update_student_voice_embedding(student_id, new_emb)
                                st.session_state["student_data"]["voice_embedding"] = new_emb
                                st.success("Voice profile updated!")
                            except Exception as exc:
                                st.error(f"Could not update voice profile: {exc}")

    st.divider()
    _, close_col = st.columns([3, 1])
    with close_col:
        if st.button(
            "Close",
            type="secondary",
            width="stretch",
            key=f"close_voice_dialog_{sub_key}",
        ):
            st.rerun()
from datetime import date, datetime
import io
import time
import numpy as np
from PIL import Image
import streamlit as st
from src.ui.base_layout import style_background_dashboard, style_base_layout
from src.components.header import header_dashboard
# from src.components.footer import footer_dashboard  # change this path if your footer lives elsewhere
from src.components.subject_card import subject_card  # change this path to wherever subject_card lives
from src.components.dialog_share_class import share_class_dialog
from src.components.dialog_add_photos import add_photos_dialog, init_add_photos_modal
from src.components.dialog_attendance_reports import attendance_reports_dialog
from src.pipelines.face_pipeline import predict_attendence
from src.pipelines.voice_pipeline import (
    get_voice_embedding,
    identify_speaker,
    process_bulk_audio,
)
from src.database.db import (
    check_teacher_exists,
    create_teacher,
    teacher_login,
    get_teacher_subjects,
    create_subject,
    get_all_students,
    get_subject_enrolled_students,
    record_bulk_attendance,
    save_confirmed_attendance,
)


def teacher_screen():
    style_background_dashboard()
    style_base_layout()
    if st.session_state.get('teacher'):
        teacher_dashboard()
        return
    if 'teacher_login_type' not in st.session_state or st.session_state.teacher_login_type == 'login':
        teacher_screen_login()
    elif st.session_state.teacher_login_type == "register":
        teacher_screen_register()


def teacher_dashboard():
    teacher_data = st.session_state['teacher']
    c1, c2 = st.columns(2, vertical_alignment='center', gap='xxlarge')
    with c1:
        header_dashboard()
    with c2:
        st.subheader(f"Welcome, {teacher_data['name']}")
        if st.button("Logout", type='secondary', key='logoutbtn', shortcut="control+backspace"):
            st.session_state.pop('teacher', None)
            st.session_state['login_type'] = None
            st.session_state['teacher_login_type'] = 'login'
            st.rerun()
    st.space()

    if "current_teacher_tab" not in st.session_state:
        st.session_state.current_teacher_tab = 'take_attendance'

    current = st.session_state.current_teacher_tab

    tab1, tab2, tab3 = st.columns(3)
    with tab1:
        type1 = "primary" if current == 'take_attendance' else "tertiary"
        if st.button('Take Attendance', type=type1, width='stretch',
                     icon=':material/ar_on_you:', key='dash_tab_take'):
            st.session_state.current_teacher_tab = 'take_attendance'
            st.rerun()
    with tab2:
        type2 = "primary" if current == 'manage_subjects' else "tertiary"
        if st.button('Manage Subjects', type=type2, width='stretch',
                     icon=':material/book_ribbon:', key='dash_tab_manage'):
            st.session_state.current_teacher_tab = 'manage_subjects'
            st.rerun()
    with tab3:
        if st.button('Attendance Records', type="tertiary", width='stretch',
                     icon=':material/cards_stack:', key='dash_tab_records'):
            attendance_reports_dialog()

    toast_feedback = st.session_state.pop("teacher_attendance_toast", None)
    if toast_feedback:
        level, msg = toast_feedback
        if level == "success":
            st.success(msg)
        elif level == "info":
            st.info(msg)
        else:
            st.warning(msg)

    st.divider()

    if current == "take_attendance":
        teacher_tab_take_attendance()
    elif current == "manage_subjects":
        teacher_tab_manage_subjects()
    elif current == "attendance_records":
        teacher_tab_attendance_records()



def _remove_confirmed_photo(digest: str) -> None:
    photos = st.session_state.get("attendance_photos", [])
    st.session_state["attendance_photos"] = [
        p for p in photos if p.get("digest") != digest
    ]
    st.session_state.pop("attendance_analysis_result", None)


def _clear_confirmed_photos() -> None:
    st.session_state["attendance_photos"] = []
    st.session_state.pop("attendance_analysis_result", None)


def teacher_tab_take_attendance():
    st.header('Take AI Attendance')
    teacher_id = st.session_state['teacher']['teacher_id']
    subjects = get_teacher_subjects(teacher_id)

    if not subjects:
        st.info("Create a subject in Manage Subjects first to take attendance.")
        return

    selected_subject = st.selectbox(
        "Select Subject",
        options=subjects,
        format_func=lambda s: f"{s['name']} ({s['subject_code']} · Section {s['section']})",
        key="take_attendance_subject_select",
    )

    face_tab, voice_tab = st.tabs(["Face Attendance", "Voice Attendance"])

    with face_tab:
        action_col1, action_col2 = st.columns(2, gap="medium")
        with action_col1:
            if st.button(
                "Add Photos",
                type="primary",
                width="stretch",
                icon=":material/add_a_photo:",
                key="open_add_photos_btn",
            ):
                init_add_photos_modal()
                add_photos_dialog()

        with action_col2:
            run_analysis = st.button(
                "Run Face Analysis",
                type="secondary",
                width="stretch",
                icon=":material/face_retouching_natural:",
                key="run_face_analysis_btn",
            )

        photos = st.session_state.get("attendance_photos", [])

        if photos:
            hdr_col, clr_col = st.columns([3, 1], vertical_alignment="center")
            with hdr_col:
                st.subheader(f"Selected Photos ({len(photos)})")
            with clr_col:
                st.button(
                    "Clear All Photos",
                    type="tertiary",
                    width="stretch",
                    icon=":material/delete_sweep:",
                    key="clear_all_attendance_photos",
                    on_click=_clear_confirmed_photos,
                )

            for row_start in range(0, len(photos), 3):
                cols = st.columns(3, gap="medium")
                for offset, photo in enumerate(photos[row_start : row_start + 3]):
                    with cols[offset]:
                        st.image(photo["bytes"], width="stretch")
                        st.caption(photo.get("name", f"Photo {row_start + offset + 1}"))
                        st.button(
                            "Remove",
                            type="tertiary",
                            width="stretch",
                            key=f"rm_confirmed_{photo['digest'][:12]}_{row_start + offset}",
                            on_click=_remove_confirmed_photo,
                            args=(photo["digest"],),
                        )
        else:
            st.info("No classroom photos added yet. Click **Add Photos** to capture or upload images.")

        if run_analysis:
            if not photos:
                st.warning("Please add at least one classroom photo before running face analysis.")
            else:
                merged_detections = {}
                total_faces = 0
                unidentified_faces = 0
                try:
                    with st.spinner("Running AI face analysis on classroom photos..."):
                        students = get_all_students()
                        student_by_id = {
                            s["student_id"]: s
                            for s in students
                            if s.get("student_id") is not None
                        }

                        for photo_idx, photo in enumerate(photos, start=1):
                            source_label = f"Photo {photo_idx}"
                            img_np = np.array(
                                Image.open(io.BytesIO(photo["bytes"])).convert("RGB")
                            )
                            detected, _, num_faces = predict_attendence(img_np)
                            total_faces += num_faces
                            recognized_ids = set(detected.keys())
                            unidentified_faces += max(0, num_faces - len(recognized_ids))

                            for sid in recognized_ids:
                                stu = student_by_id.get(sid)
                                if sid not in merged_detections:
                                    merged_detections[sid] = {
                                        "student_id": sid,
                                        "name": stu["name"] if stu else f"Student {sid}",
                                        "sources": [source_label],
                                        "status": "Present",
                                    }
                                elif source_label not in merged_detections[sid]["sources"]:
                                    merged_detections[sid]["sources"].append(source_label)

                        scan_time_str = datetime.now().astimezone().strftime("%I:%M %p")
                        present_students = [
                            {
                                "student_id": rec["student_id"],
                                "name": rec["name"],
                                "sources": rec["sources"],
                                "source_text": ", ".join(rec["sources"]),
                                "attendance_time": scan_time_str,
                                "status": "Present",
                                "method": "AI",
                            }
                            for rec in sorted(
                                merged_detections.values(),
                                key=lambda r: str(r["student_id"]),
                            )
                        ]
                        st.session_state["attendance_analysis_result"] = {
                            "subject": selected_subject,
                            "subject_code": selected_subject["subject_code"],
                            "subject_name": selected_subject["name"],
                            "attendance_date": date.today().isoformat(),
                            "attendance_time": scan_time_str,
                            "total_photos": len(photos),
                            "total_faces": total_faces,
                            "unidentified_faces": unidentified_faces,
                            "present_students": present_students,
                            "saved": False,
                        }
                        st.session_state["report_save_status"] = "Unsaved Changes"
                        st.session_state["attendance_report_view"] = "pending"
                except Exception as exc:
                    st.error(f"Face analysis failed: {exc}")

        analysis = st.session_state.get("attendance_analysis_result")
        if analysis:
            st.divider()
            st.subheader(f"Analysis Results — {analysis['subject_name']} ({analysis['subject_code']})")
            st.write(
                f"Detected **{analysis['total_faces']}** face(s) across **{analysis.get('total_photos', len(photos))}** photo(s); "
                f"recognized **{len(analysis['present_students'])}** unique student(s)."
            )
            if analysis.get("unidentified_faces", 0) > 0:
                st.warning(
                    f"{analysis['unidentified_faces']} unidentified face(s) were not matched to registered students and were excluded."
                )
            if analysis["present_students"]:
                for student in analysis["present_students"]:
                    st.success(
                        f"Present: {student['name']} (ID: {student['student_id']}) — "
                        f"Source: {student.get('source_text', 'Photo')}"
                    )
                save_col, report_col = st.columns(2, gap="medium")
                with save_col:
                    if st.button(
                        "Save Attendance",
                        type="primary",
                        width="stretch",
                        icon=":material/check_circle:",
                        key="save_face_attendance_btn",
                    ):
                        try:
                            res = save_confirmed_attendance(
                                analysis["present_students"],
                                selected_subject,
                                attendance_date=analysis.get("attendance_date"),
                            )
                            analysis["saved"] = True
                            st.session_state["report_save_status"] = "Saved"
                            st.success(
                                f"Saved attendance for {res['saved_count']} student(s) "
                                f"({res['skipped_duplicates']} duplicate(s) skipped)."
                            )
                        except Exception as exc:
                            st.session_state["report_save_status"] = "Save Failed"
                            st.error(f"Could not save attendance: {exc}")
                with report_col:
                    if st.button(
                        "View Attendance Reports",
                        type="tertiary",
                        width="stretch",
                        icon=":material/cards_stack:",
                        key="open_reports_from_analysis_btn",
                    ):
                        attendance_reports_dialog()
            else:
                st.info("No registered students were recognized in the selected photos.")

    with voice_tab:
        st.write(
            "Record classroom roll-call audio or upload an audio clip to identify students by voice."
        )
        rec_audio = st.audio_input(
            "Record voice attendance",
            key="teacher_voice_attendance_mic",
        )
        up_audio = st.file_uploader(
            "Or upload an audio file",
            type=["wav", "mp3", "m4a", "ogg"],
            key="teacher_voice_attendance_file",
        )

        if st.button(
            "Run Voice Analysis",
            type="primary",
            width="stretch",
            icon=":material/graphic_eq:",
            key="run_voice_analysis_btn",
        ):
            audio_source = rec_audio or up_audio
            if not audio_source:
                st.warning("Please record or upload audio before running voice analysis.")
            else:
                try:
                    with st.spinner("Running AI voice analysis..."):
                        enrolled = get_subject_enrolled_students(selected_subject)
                        candidate_pool = enrolled if enrolled else get_all_students()
                        candidates = {
                            s["student_id"]: s["voice_embedding"]
                            for s in candidate_pool
                            if s.get("voice_embedding")
                        }
                        if not candidates:
                            st.warning(
                                "No enrolled voice profiles found for this subject. "
                                "Students can enroll their voice during registration or from their dashboard."
                            )
                        else:
                            audio_bytes = audio_source.getvalue()
                            matches = process_bulk_audio(audio_bytes, candidates, threshold=0.65)
                            if not matches:
                                emb = get_voice_embedding(audio_bytes)
                                sid, score = identify_speaker(emb, candidates, threshold=0.65)
                                if sid is not None:
                                    matches = {sid: float(score)}

                            name_map = {
                                s["student_id"]: s["name"] for s in candidate_pool
                            }
                            present_students = [
                                {
                                    "student_id": sid,
                                    "name": name_map.get(sid, f"Student {sid}"),
                                    "score": float(score),
                                }
                                for sid, score in sorted(
                                    matches.items(), key=lambda kv: kv[1], reverse=True
                                )
                            ]
                            st.session_state["voice_analysis_result"] = {
                                "subject_code": selected_subject["subject_code"],
                                "subject_name": selected_subject["name"],
                                "present_students": present_students,
                            }
                except Exception as exc:
                    st.error(f"Voice analysis failed: {exc}")

        voice_res = st.session_state.get("voice_analysis_result")
        if voice_res:
            st.divider()
            st.subheader(
                f"Voice Analysis Results — {voice_res['subject_name']} ({voice_res['subject_code']})"
            )
            if voice_res["present_students"]:
                for stu in voice_res["present_students"]:
                    st.success(
                        f"Present: {stu['name']} (ID: {stu['student_id']}) — "
                        f"Voice match {stu['score']:.0%}"
                    )
                if st.button(
                    "Save Voice Attendance",
                    type="primary",
                    icon=":material/check_circle:",
                    key="save_voice_attendance_btn",
                ):
                    try:
                        sids = [s["student_id"] for s in voice_res["present_students"]]
                        count, _ = record_bulk_attendance(sids, selected_subject, method="AI")
                        st.success(f"Saved voice attendance for {count} student(s)!")
                    except Exception as exc:
                        st.error(f"Could not save voice attendance: {exc}")
            else:
                st.info("No enrolled student voices were recognized in the audio.")


@st.dialog("Create New Subject")
def create_subject_dialog(teacher_id):
    subject_name = st.text_input("Subject name", placeholder="e.g. Data Structures", key="new_subject_name")
    subject_code = st.text_input("Subject code", placeholder="e.g. CSE2001", key="new_subject_code")
    subject_section = st.text_input("Section", placeholder="e.g. A", key="new_subject_section")

    if st.button("Create", type="primary", width="stretch", key="create_subject_submit"):
        if not subject_name or not subject_code or not subject_section:
            st.error("All fields are required!")
            return
        try:
            create_subject(subject_code, subject_name, subject_section, teacher_id)
            st.toast("Subject created!", icon="✅")
            time.sleep(1)
            st.rerun()
        except Exception as e:
            st.error(f"Unexpected error: {e}")


def teacher_tab_manage_subjects():
    teacher_id = st.session_state['teacher']['teacher_id']
    col1, col2 = st.columns(2)
    with col1:
        st.header('Manage Subjects', width='stretch')

    with col2:
        if st.button('Create New Subject', width='stretch', key='open_create_subject'):
            create_subject_dialog(teacher_id)

    # LIST all SUBJECTS
    subjects = get_teacher_subjects(teacher_id)
    if subjects:
        for idx, sub in enumerate(subjects):
            stats = [
                ("👥", "Students", sub['total_students']),
                ("🕒", "Classes", sub['total_classes']),
            ]

            def share_btn(sub=sub, idx=idx):
                if st.button(
                    "Share Link",
                    key=f"share_{sub['subject_code']}_{idx}",
                    icon=":material/share:",
                ):
                    share_class_dialog(sub['name'], sub['subject_code'], sub.get('section'))
                st.space()

            subject_card(
                name=sub['name'],
                code=sub['subject_code'],
                section=sub['section'],
                stats=stats,
                footer_callback=share_btn,
            )
    else:
        st.info("NO SUBJECTS FOUND. CREATE ONE ABOVE")


def teacher_tab_attendance_records():
    st.header('Attendance Records')


def teacher_screen_login():
    c1, c2 = st.columns([3, 2], vertical_alignment='center', gap='large')
    with c1:
        header_dashboard()
    with c2:
        if st.button("Go back to Home", type='secondary', key='loginbackbtn', shortcut="control+backspace"):
            st.session_state['login_type'] = None
            st.session_state['teacher_login_type'] = 'login'
            st.rerun()

    st.header('Login using password', text_alignment='center')
    st.space()
    st.space()
    teacher_username = st.text_input("Enter username", placeholder='sujayshaw')
    teacher_pass = st.text_input("Enter password", type='password', placeholder='Enter password')
    st.divider()
    btnc1, btnc2 = st.columns(2)
    with btnc1:
        if st.button('Login', icon=':material/passkey:', shortcut='control+enter', width='stretch'):
            user = teacher_login(teacher_username, teacher_pass)
            if user:
                st.session_state['teacher'] = user
                st.toast("Welcome back!", icon="👋")
                time.sleep(1)
                st.rerun()
            else:
                st.error("Invalid username and password combo")
    with btnc2:
        if st.button('Register Instead', type="primary", icon=':material/passkey:', width='stretch'):
            st.session_state.teacher_login_type = 'register'
            st.rerun()


def register_teacher(teacher_username, teacher_name, teacher_pass, teacher_pass_confirm):
    if not teacher_username or not teacher_name or not teacher_pass or not teacher_pass_confirm:
        return False, "All Fields are required!"
    if check_teacher_exists(teacher_username):
        return False, "Username already taken"
    if teacher_pass != teacher_pass_confirm:
        return False, "Password doesn't match"
    try:
        create_teacher(teacher_username, teacher_pass, teacher_name)
        return True, "Successfully Created! Login Now"
    except Exception as e:
        return False, "Unexpected Error!"


def teacher_screen_register():
    c1, c2 = st.columns([3, 2], vertical_alignment='center', gap='large')
    with c1:
        header_dashboard()
    with c2:
        if st.button("Go back to Home", type='secondary', key='registerbackbtn', shortcut="control+backspace"):
            st.session_state['login_type'] = None
            st.session_state['teacher_login_type'] = 'login'
            st.rerun()

    st.header('Register your teacher profile', text_alignment='center')
    st.space()
    st.space()
    teacher_username = st.text_input("Enter username", placeholder='@sujay', key='reg_username')
    teacher_name = st.text_input("Enter name", placeholder='Sujay Shaw', key='reg_name')
    teacher_pass = st.text_input("Enter password", type='password', key='reg_password')
    teacher_pass_confirm = st.text_input("Confirm password", type='password', key='reg_confirm')
    st.divider()

    if st.button('Register', type='primary', width='stretch', key='register_submit'):
        ok, msg = register_teacher(teacher_username, teacher_name, teacher_pass, teacher_pass_confirm)
        if ok:
            st.success(msg)
            time.sleep(1)
            st.session_state.teacher_login_type = 'login'
            st.rerun()
        else:
            st.error(msg)
from datetime import date, datetime
from src.database.config import supabase
import bcrypt

def hash_pass(pwd):
    return bcrypt.hashpw(pwd.encode(),bcrypt.gensalt()).decode()
def check_pass(pwd,hashed):
    return bcrypt.checkpw(pwd.encode(),hashed.encode())


def check_teacher_exists(username):
    response=supabase.table("teachers").select("username").eq("username",username.strip()).execute()
    return len(response.data)>0

def create_teacher(username,password,name):
    data={"username":username.strip(),"password":hash_pass(password),"name":name}
    response=supabase.table("teachers").insert(data).execute()
    return response.data
def teacher_login(username,password):
    response=supabase.table("teachers").select("*").eq("username",username.strip()).execute()
    if response.data:
        teacher=response.data[0]
        if check_pass(password,teacher['password']):
            return teacher
    return None
def get_all_students():
    response = supabase.table('students').select("*").execute()
    return response.data
def create_student(new_name,face_embedding=None,voice_embedding=None):
    data={'name':new_name,'face_embedding':face_embedding,'voice_embedding':voice_embedding}
    response= supabase.table('students').insert(data).execute()
    return response.data
def create_subject(subject_code,name,section,teacher_id):
    data={"subject_code": subject_code,"name":name,"section":section,"teacher_id":teacher_id}
    response=supabase.table("subjects").insert(data).execute()
    return response.data
def get_teacher_subjects(teacher_id):
    response=supabase.table('subjects').select("*,subject_students(count),attendence_logs(timestamp)").eq("teacher_id",teacher_id).execute()
    subjects=response.data
    for sub in subjects:
        student_counts = sub.get("subject_students") or sub.get("subjects_student") or []
        sub['total_students'] = student_counts[0].get('count', 0) if student_counts else 0
        attendance=sub.get('attendence_logs',[])
        unique_sessions=len(set(log['timestamp'] for log in attendance))
        sub['total_classes']=unique_sessions
        sub.pop('subject_students',None)
        sub.pop('attendence_logs',None)
    return subjects


def get_subject_by_code(subject_code):
    """Look up a subject record by its unique subject_code."""
    code = (subject_code or "").strip()
    if not code:
        return None
    response = supabase.table("subjects").select("*").eq("subject_code", code).execute()
    if response.data:
        return response.data[0]
    response = supabase.table("subjects").select("*").ilike("subject_code", code).execute()
    if response.data:
        return response.data[0]
    return None


def _subject_link_candidates(subject):
    """Return candidate foreign-key (column, value) pairs for subject_students."""
    candidates = []
    if subject.get("subject_id") is not None:
        candidates.append(("subject_id", subject["subject_id"]))
    if subject.get("subject_code") is not None:
        candidates.append(("subject_code", subject["subject_code"]))
    return candidates


def enroll_student_in_subject(student_id, subject):
    """Enroll a student into a subject if not already enrolled."""
    last_error = None
    for col, val in _subject_link_candidates(subject):
        try:
            existing = (
                supabase.table("subject_students")
                .select("*")
                .eq("student_id", student_id)
                .eq(col, val)
                .execute()
            )
            if existing.data:
                return True, "already_enrolled"
            supabase.table("subject_students").insert(
                {"student_id": student_id, col: val}
            ).execute()
            return True, "enrolled"
        except Exception as exc:
            last_error = exc
            continue
    raise last_error or ValueError("Could not enroll student in subject.")


def get_student_enrolled_subjects(student_id):
    """Return all subject records in which the given student is enrolled."""
    try:
        response = (
            supabase.table("subject_students")
            .select("*, subjects(*)")
            .eq("student_id", student_id)
            .execute()
        )
        subjects = [
            row["subjects"]
            for row in (response.data or [])
            if isinstance(row.get("subjects"), dict)
        ]
        if subjects or not response.data:
            return subjects
    except Exception:
        pass

    rows = (
        supabase.table("subject_students")
        .select("*")
        .eq("student_id", student_id)
        .execute()
        .data
        or []
    )
    if not rows:
        return []

    for col in ("subject_id", "subject_code"):
        values = [row[col] for row in rows if row.get(col) is not None]
        if values:
            return (
                supabase.table("subjects")
                .select("*")
                .in_(col, values)
                .execute()
                .data
                or []
            )
    return []


def get_all_subjects():
    """Return all available subjects ordered by name."""
    subjects = supabase.table("subjects").select("*").execute().data or []
    return sorted(subjects, key=lambda s: str(s.get("name", "")).lower())


def unenroll_student_from_subject(student_id, subject):
    """Remove a student's enrollment from a subject."""
    last_error = None
    for col, val in _subject_link_candidates(subject):
        try:
            supabase.table("subject_students").delete().eq(
                "student_id", student_id
            ).eq(col, val).execute()
            return True
        except Exception as exc:
            last_error = exc
            continue
    raise last_error or ValueError("Could not unenroll student from subject.")


def _is_present_log(log):
    """Determine whether an attendance log entry represents presence."""
    if log.get("status") is not None:
        return str(log["status"]).strip().lower() in {"present", "p", "1", "true", "yes"}
    if log.get("is_present") is not None:
        return bool(log["is_present"])
    if log.get("present") is not None:
        return bool(log["present"])
    return True


def _compute_subject_attendance(logs, student_id):
    """Compute total classes, attended classes, percentage, and status label."""
    logs = logs or []
    all_sessions = {log["timestamp"] for log in logs if log.get("timestamp") is not None}
    total_classes = len(all_sessions)

    attended_sessions = {
        log["timestamp"]
        for log in logs
        if log.get("student_id") == student_id
        and log.get("timestamp") is not None
        and _is_present_log(log)
    }
    attended_classes = len(attended_sessions)

    if total_classes == 0 and logs:
        # Fallback if logs do not carry timestamps
        total_classes = len(logs)
        attended_classes = sum(
            1
            for log in logs
            if log.get("student_id") == student_id and _is_present_log(log)
        )

    if total_classes == 0:
        return 0, 0, 0.0, "No Classes Yet"

    pct = round((attended_classes / total_classes) * 100, 1)
    if pct >= 75.0:
        status = "Good Standing"
    elif pct >= 60.0:
        status = "Needs Attention"
    else:
        status = "Low Attendance"
    return total_classes, attended_classes, pct, status


def get_student_enrolled_subjects_with_stats(student_id):
    """Return student's enrolled subjects enriched with real attendance stats."""
    subjects = get_student_enrolled_subjects(student_id)
    if not subjects:
        return []

    logs_by_key = {}
    for col in ("subject_id", "subject_code"):
        values = [sub[col] for sub in subjects if sub.get(col) is not None]
        if not values:
            continue
        try:
            joined_rows = (
                supabase.table("subjects")
                .select("*, attendence_logs(*)")
                .in_(col, values)
                .execute()
                .data
                or []
            )
            for row in joined_rows:
                key = row.get(col)
                if key is not None:
                    logs_by_key[(col, key)] = row.get("attendence_logs") or []
            if logs_by_key:
                break
        except Exception:
            try:
                raw_logs = (
                    supabase.table("attendence_logs")
                    .select("*")
                    .in_(col, values)
                    .execute()
                    .data
                    or []
                )
                for log in raw_logs:
                    key = log.get(col)
                    if key is not None:
                        logs_by_key.setdefault((col, key), []).append(log)
                break
            except Exception:
                continue

    enriched = []
    for sub in subjects:
        sub_copy = dict(sub)
        sub_logs = []
        for col in ("subject_id", "subject_code"):
            if sub_copy.get(col) is not None and (col, sub_copy[col]) in logs_by_key:
                sub_logs = logs_by_key[(col, sub_copy[col])]
                break
        total_classes, attended_classes, pct, status = _compute_subject_attendance(
            sub_logs, student_id
        )
        sub_copy["total_classes"] = total_classes
        sub_copy["attended_classes"] = attended_classes
        sub_copy["attendance_pct"] = pct
        sub_copy["attendance_status"] = status
        enriched.append(sub_copy)

    return enriched


def update_student_voice_embedding(student_id, voice_embedding):
    """Persist a student's voice embedding to the students table."""
    response = (
        supabase.table("students")
        .update({"voice_embedding": voice_embedding})
        .eq("student_id", student_id)
        .execute()
    )
    return response.data


def get_subject_enrolled_students(subject):
    """Return enrolled student rows for a given subject."""
    for col, val in _subject_link_candidates(subject):
        try:
            rows = (
                supabase.table("subject_students")
                .select("student_id")
                .eq(col, val)
                .execute()
                .data
                or []
            )
            student_ids = [
                r["student_id"] for r in rows if r.get("student_id") is not None
            ]
            if not student_ids:
                return []
            return (
                supabase.table("students")
                .select("*")
                .in_("student_id", student_ids)
                .execute()
                .data
                or []
            )
        except Exception:
            continue
    return get_all_students()


def record_attendance_log(student_id, subject, timestamp=None, method=None):
    """Insert an attendance log row for a student and subject."""
    ts = timestamp or datetime.now().astimezone().isoformat()
    if str(ts)[:10] > date.today().isoformat():
        raise ValueError("Future-date attendance cannot be recorded.")
    last_error = None
    for col, val in _subject_link_candidates(subject):
        extras_list = []
        if method:
            extras_list.append({"status": "Present", "method": method})
        extras_list.extend([{"status": "present"}, {}])
        for extra in extras_list:
            try:
                payload = {"student_id": student_id, col: val, "timestamp": ts, **extra}
                supabase.table("attendence_logs").insert(payload).execute()
                return True
            except Exception as exc:
                last_error = exc
                continue
    raise last_error or ValueError("Could not record attendance log.")


def record_bulk_attendance(student_ids, subject, timestamp=None, method=None):
    """Record attendance logs for multiple recognized students in one session."""
    ts = timestamp or datetime.now().astimezone().isoformat()
    recorded = 0
    for sid in student_ids:
        if record_attendance_log(sid, subject, timestamp=ts, method=method):
            recorded += 1
    return recorded, ts


def _format_attendance_time(raw_timestamp):
    """Extract a formatted local time string only if the stored timestamp includes a real time."""
    if not raw_timestamp:
        return "—"
    raw = str(raw_timestamp).strip()
    if "T" not in raw and " " not in raw:
        return "—"
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is not None:
            dt = dt.astimezone()
        return dt.strftime("%I:%M %p")
    except Exception:
        return "—"


def _extract_attendance_method(row):
    """Return the stored attendance method (AI/Manual) when present in the DB row."""
    raw = row.get("method") or row.get("attendance_method") or row.get("source")
    if raw is None or not str(raw).strip():
        return "—"
    cleaned = str(raw).strip()
    lower = cleaned.lower()
    if lower in {"ai", "face", "voice"}:
        return "AI"
    if lower == "manual":
        return "Manual"
    return cleaned


def get_academic_session_start(subject=None, earliest_log_date=None):
    """Resolve the academic session start date dynamically without hardcoding a calendar year."""
    today = date.today()
    default_start = date(today.year, 7, 1) if today.month >= 7 else date(today.year - 1, 7, 1)

    if isinstance(subject, dict):
        for key in ("session_start_date", "start_date"):
            raw = subject.get(key)
            if raw:
                try:
                    parsed = date.fromisoformat(str(raw)[:10])
                    if parsed <= today:
                        default_start = parsed
                        break
                except Exception:
                    pass

    if earliest_log_date:
        try:
            earliest = date.fromisoformat(str(earliest_log_date)[:10])
            if earliest < default_start and earliest <= today:
                default_start = earliest
        except Exception:
            pass

    return default_start


def _insert_attendance_row_with_fallback(
    student_id, col, val, timestamp, student_name=None, att_date=None, method=None
):
    """Insert one attendance log row using full metadata when supported, falling back to core columns."""
    full_extra = {
        "status": "Present",
        **({"student_name": student_name} if student_name else {}),
        **({"attendance_date": att_date} if att_date else {}),
        **({"method": method} if method else {}),
    }
    candidate_extras = [full_extra]
    if method:
        candidate_extras.append({"status": "Present", "method": method})
    candidate_extras.extend([{"status": "Present"}, {}])

    last_error = None
    for extra in candidate_extras:
        try:
            payload = {"student_id": student_id, col: val, "timestamp": timestamp, **extra}
            supabase.table("attendence_logs").insert(payload).execute()
            return "inserted"
        except Exception as exc:
            err_str = str(exc).lower()
            if "duplicate" in err_str or "23505" in err_str or "unique" in err_str:
                return "duplicate"
            last_error = exc
            continue
    raise last_error or ValueError("Could not save attendance record.")


def save_confirmed_attendance(present_students, subject, attendance_date=None, default_method="AI"):
    """Persist confirmed attendance records without creating duplicates for (student, subject, date)."""
    today_iso = date.today().isoformat()
    att_date = attendance_date or today_iso
    if str(att_date)[:10] > today_iso:
        raise ValueError("Future-date attendance cannot be recorded.")

    now_local = datetime.now().astimezone()
    if att_date == today_iso:
        now_ts = now_local.isoformat()
    else:
        # Preserve the exact selected historical date with current time-of-day offset
        now_ts = f"{att_date}T{now_local.strftime('%H:%M:%S%z')}"
        if len(now_ts) >= 5 and now_ts[-5] in ("+", "-") and ":" not in now_ts[-5:]:
            now_ts = f"{now_ts[:-2]}:{now_ts[-2:]}"

    # Deduplicate incoming student records by unique student_id
    unique_students = {}
    for stu in present_students or []:
        sid = stu.get("student_id")
        if sid is not None and sid not in unique_students:
            unique_students[sid] = stu

    if not unique_students:
        return {"saved_count": 0, "skipped_duplicates": 0, "attendance_date": att_date}

    last_error = None
    for col, val in _subject_link_candidates(subject):
        try:
            existing_rows = (
                supabase.table("attendence_logs")
                .select("*")
                .eq(col, val)
                .execute()
                .data
                or []
            )
            already_logged_ids = {
                row.get("student_id")
                for row in existing_rows
                if row.get("student_id") is not None
                and str(row.get("attendance_date") or row.get("timestamp", ""))[:10] == att_date
            }

            saved_count = 0
            skipped_duplicates = 0
            for sid, stu in unique_students.items():
                if sid in already_logged_ids:
                    skipped_duplicates += 1
                    continue
                row_method = stu.get("method") or default_method
                outcome = _insert_attendance_row_with_fallback(
                    student_id=sid,
                    col=col,
                    val=val,
                    timestamp=now_ts,
                    student_name=stu.get("name"),
                    att_date=att_date,
                    method=row_method,
                )
                if outcome == "inserted":
                    saved_count += 1
                    already_logged_ids.add(sid)
                else:
                    skipped_duplicates += 1

            return {
                "saved_count": saved_count,
                "skipped_duplicates": skipped_duplicates,
                "attendance_date": att_date,
            }
        except Exception as exc:
            last_error = exc
            continue

    raise last_error or ValueError("Could not save confirmed attendance.")


def get_subject_attendance_records(subject, attendance_date=None):
    """Fetch saved attendance records for a subject (optionally filtered to YYYY-MM-DD)."""
    students = get_all_students()
    student_map = {s["student_id"]: s.get("name", f"Student {s['student_id']}") for s in students}

    for col, val in _subject_link_candidates(subject):
        try:
            rows = (
                supabase.table("attendence_logs")
                .select("*")
                .eq(col, val)
                .execute()
                .data
                or []
            )
            deduped = {}
            for row in rows:
                sid = row.get("student_id")
                ts = str(row.get("timestamp", ""))
                row_date = str(row.get("attendance_date") or ts[:10])
                if attendance_date and row_date != attendance_date:
                    continue
                if sid is None or sid in deduped:
                    continue
                deduped[sid] = {
                    "student_id": sid,
                    "name": row.get("student_name") or student_map.get(sid, f"Student {sid}"),
                    "source_text": row_date or "Saved Record",
                    "status": "Present" if _is_present_log(row) else str(row.get("status", "Present")),
                }
            return list(deduped.values())
        except Exception:
            continue
    return []


def get_subject_attendance_history(
    subject, attendance_date=None, start_date=None, end_date=None
):
    """Fetch saved attendance records for a date or date range plus absent enrolled students."""
    today_iso = date.today().isoformat()
    if attendance_date and not start_date and not end_date:
        start_date = attendance_date
        end_date = attendance_date
    if end_date and end_date > today_iso:
        end_date = today_iso

    all_students = get_all_students()
    student_map = {
        s["student_id"]: s.get("name", f"Student {s['student_id']}")
        for s in all_students
        if s.get("student_id") is not None
    }
    enrolled_students = get_subject_enrolled_students(subject)
    enrolled_map = {
        s["student_id"]: s.get("name", f"Student {s['student_id']}")
        for s in enrolled_students
        if s.get("student_id") is not None
    }

    rows = []
    for col, val in _subject_link_candidates(subject):
        try:
            rows = (
                supabase.table("attendence_logs")
                .select("*")
                .eq(col, val)
                .execute()
                .data
                or []
            )
            break
        except Exception:
            continue

    all_log_dates = []
    records_by_key = {}
    session_dates_in_range = set()

    for row in rows:
        sid = row.get("student_id")
        if sid is None:
            continue
        ts = str(row.get("timestamp", ""))
        row_date = str(row.get("attendance_date") or ts[:10])
        if not row_date or row_date > today_iso:
            continue
        all_log_dates.append(row_date)
        if start_date and row_date < start_date:
            continue
        if end_date and row_date > end_date:
            continue

        session_dates_in_range.add(row_date)
        key = (sid, row_date)
        if key in records_by_key:
            continue
        is_present = _is_present_log(row)
        records_by_key[key] = {
            "student_id": sid,
            "name": row.get("student_name")
            or enrolled_map.get(sid)
            or student_map.get(sid, f"Student {sid}"),
            "date": row_date,
            "attendance_time": _format_attendance_time(ts),
            "source_text": row_date or "Saved Record",
            "status": "Present" if is_present else "Absent",
            "method": _extract_attendance_method(row),
        }

    # Populate Absent rows for enrolled students on every active session date (or selected single date)
    target_dates = set(session_dates_in_range)
    if start_date and end_date and start_date == end_date:
        target_dates.add(start_date)

    if enrolled_map and target_dates:
        for sess_date in target_dates:
            for sid, name in enrolled_map.items():
                key = (sid, sess_date)
                if key not in records_by_key:
                    records_by_key[key] = {
                        "student_id": sid,
                        "name": name,
                        "date": sess_date,
                        "attendance_time": "—",
                        "source_text": sess_date,
                        "status": "Absent",
                        "method": "—",
                    }

    earliest_log = min(all_log_dates) if all_log_dates else None
    session_start = get_academic_session_start(subject, earliest_log_date=earliest_log)

    result = sorted(
        records_by_key.values(),
        key=lambda r: (r.get("date", ""), str(r.get("student_id", ""))),
        reverse=True,
    )
    unique_student_ids = set(enrolled_map.keys()) | {r["student_id"] for r in result}
    return {
        "records": result,
        "enrolled_count": len(unique_student_ids),
        "session_start": session_start.isoformat(),
        "session_dates": sorted(target_dates),
    }


def delete_attendance_record(student_id, subject, attendance_date):
    """Delete saved attendance log(s) for a student, subject, and YYYY-MM-DD date."""
    for col, val in _subject_link_candidates(subject):
        try:
            rows = (
                supabase.table("attendence_logs")
                .select("*")
                .eq("student_id", student_id)
                .eq(col, val)
                .execute()
                .data
                or []
            )
            deleted = 0
            for row in rows:
                ts = str(row.get("timestamp", ""))
                row_date = str(row.get("attendance_date") or ts[:10])
                if row_date != attendance_date:
                    continue
                if row.get("id") is not None:
                    supabase.table("attendence_logs").delete().eq("id", row["id"]).execute()
                else:
                    supabase.table("attendence_logs").delete().eq(
                        "student_id", student_id
                    ).eq(col, val).eq("timestamp", row["timestamp"]).execute()
                deleted += 1
            return deleted
        except Exception:
            continue
    return 0

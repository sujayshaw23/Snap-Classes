import csv
from datetime import date, datetime, timedelta
from html import escape
import io
import streamlit as st
import streamlit.components.v1 as components

from src.database.db import (
    delete_attendance_record,
    get_academic_session_start,
    get_subject_attendance_history,
    get_subject_enrolled_students,
    get_teacher_subjects,
    save_confirmed_attendance,
)


_SAVE_STATUS_STYLES = {
    "Saved": ("Saved", "#DCFCE7", "#15803D"),
    "Unsaved Changes": ("Unsaved Changes", "#FEF3C7", "#B45309"),
    "Saving...": ("Saving...", "#E0E3FF", "#5865F2"),
    "Save Failed": ("Save Failed", "#FEE2E2", "#B91C1C"),
}


def _apply_attendance_reports_css() -> None:
    """Apply clean Snap Class modal styling, summary cards, table, and calendar rules."""
    st.markdown(
        """
        <style>
            [data-testid="stDialog"] {
                background-color: rgba(15, 27, 92, 0.45) !important;
                backdrop-filter: blur(4px);
            }
            [data-testid="stDialog"] div[role="dialog"] {
                background-color: #FFFDF9 !important;
                border-radius: 22px !important;
                padding: 1.5rem 1.75rem !important;
                box-shadow: 0 24px 60px rgba(15, 27, 92, 0.22) !important;
                max-width: 96vw !important;
                width: min(980px, 96vw) !important;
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
            /* Keep BaseWeb calendar popover clean without altering layout */
            [data-baseweb="calendar"] button {
                background: transparent !important;
                color: #0F1B5C !important;
                padding: 4px 8px !important;
                border-radius: 8px !important;
            }
            [data-baseweb="calendar"] [aria-selected="true"],
            [data-baseweb="calendar"] button[aria-selected="true"] {
                background: #5865F2 !important;
                color: #FFFFFF !important;
            }
            [data-baseweb="calendar"] [data-sc-disabled="true"],
            [data-baseweb="calendar"] [data-sc-disabled="true"]:hover {
                opacity: 0.35 !important;
                color: #94A3B8 !important;
                background: transparent !important;
                pointer-events: none !important;
                cursor: not-allowed !important;
                transform: none !important;
            }
            [data-baseweb="calendar"] [data-sc-clickable="true"] {
                opacity: 1 !important;
                pointer-events: auto !important;
                cursor: pointer !important;
            }
            .report-subtitle {
                color: #64748B;
                font-size: 0.95rem;
                margin: 0;
            }
            .save-status-wrap {
                display: flex;
                justify-content: flex-end;
                align-items: center;
            }
            .save-status-pill {
                display: inline-flex;
                align-items: center;
                gap: 6px;
                font-family: 'Outfit', sans-serif;
                font-size: 0.84rem;
                font-weight: 700;
                padding: 6px 14px;
                border-radius: 9999px;
                white-space: nowrap;
            }
            .summary-grid {
                display: grid;
                grid-template-columns: repeat(4, minmax(0, 1fr));
                gap: 12px;
                margin: 0.85rem 0 1rem 0;
            }
            .summary-card {
                background: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-top: 4px solid #5865F2;
                border-radius: 16px;
                padding: 14px 16px;
                box-shadow: 0 4px 14px rgba(15, 27, 92, 0.05);
            }
            .summary-card.total { border-top-color: #0F1B5C; }
            .summary-card.present { border-top-color: #16A34A; }
            .summary-card.absent { border-top-color: #DC2626; }
            .summary-card.rate { border-top-color: #5865F2; }
            .summary-label {
                font-size: 0.78rem;
                font-weight: 700;
                color: #64748B;
                text-transform: uppercase;
                letter-spacing: 0.04em;
                margin-bottom: 4px;
            }
            .summary-value {
                font-family: 'Outfit', sans-serif;
                font-size: 1.6rem;
                font-weight: 800;
                color: #0F1B5C;
                line-height: 1.15;
            }
            .summary-card.present .summary-value { color: #15803D; }
            .summary-card.absent .summary-value { color: #B91C1C; }
            .summary-card.rate .summary-value { color: #5865F2; }
            .summary-sub {
                font-size: 0.76rem;
                color: #64748B;
                margin-top: 3px;
            }
            .report-meta-bar {
                display: flex;
                flex-wrap: wrap;
                gap: 8px;
                margin: 0.4rem 0 0.85rem 0;
            }
            .report-meta-pill {
                background: #E0E3FF;
                color: #0F1B5C;
                font-size: 0.8rem;
                font-weight: 600;
                padding: 4px 11px;
                border-radius: 9999px;
            }
            .report-warn-pill {
                background: #FEF3C7;
                color: #92400E;
                font-size: 0.8rem;
                font-weight: 600;
                padding: 4px 11px;
                border-radius: 9999px;
            }
            .report-table-wrap {
                max-height: 360px;
                overflow-y: auto;
                overflow-x: auto;
                background: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 16px;
                box-shadow: 0 4px 16px rgba(15, 27, 92, 0.05);
                margin-bottom: 1rem;
            }
            .report-table {
                width: 100%;
                border-collapse: collapse;
                font-family: 'Outfit', 'Montserrat', sans-serif;
                font-size: 0.9rem;
                min-width: 720px;
            }
            .report-table thead th {
                position: sticky;
                top: 0;
                background: #F8FAFC;
                color: #0F1B5C;
                font-weight: 700;
                text-align: left;
                padding: 12px 14px;
                border-bottom: 1px solid #E2E8F0;
                z-index: 1;
                white-space: nowrap;
            }
            .report-table tbody td {
                padding: 11px 14px;
                color: #1E293B;
                border-bottom: 1px solid #F1F5F9;
                vertical-align: middle;
            }
            .report-table tbody tr:last-child td {
                border-bottom: none;
            }
            .report-table tbody tr:hover td {
                background: #F8FAFF;
            }
            .report-id-pill {
                background: #E0E3FF;
                color: #5865F2;
                font-family: 'Source Code Pro', monospace;
                font-weight: 700;
                font-size: 0.82rem;
                padding: 3px 8px;
                border-radius: 6px;
                display: inline-block;
            }
            .report-status-present {
                display: inline-flex;
                align-items: center;
                gap: 5px;
                background: #DCFCE7;
                color: #15803D;
                font-weight: 700;
                font-size: 0.82rem;
                padding: 4px 11px;
                border-radius: 9999px;
                white-space: nowrap;
            }
            .report-status-absent {
                display: inline-flex;
                align-items: center;
                gap: 5px;
                background: #FEE2E2;
                color: #B91C1C;
                font-weight: 700;
                font-size: 0.82rem;
                padding: 4px 11px;
                border-radius: 9999px;
                white-space: nowrap;
            }
            .method-pill {
                display: inline-block;
                background: #F1F5F9;
                color: #334155;
                font-size: 0.78rem;
                font-weight: 700;
                padding: 3px 9px;
                border-radius: 9999px;
                white-space: nowrap;
            }
            .method-pill.ai {
                background: #E0E3FF;
                color: #5865F2;
            }
            .method-pill.manual {
                background: #FCE7F3;
                color: #BE185D;
            }
            .report-empty-box {
                background: #FFFFFF;
                border: 1px dashed #CBD5E1;
                border-radius: 16px;
                padding: 2rem 1.25rem;
                text-align: center;
                color: #64748B;
                margin: 0.5rem 0 1rem 0;
            }
            @media (max-width: 820px) {
                .summary-grid {
                    grid-template-columns: repeat(2, minmax(0, 1fr));
                }
            }
            @media (max-width: 640px) {
                [data-testid="stDialog"] div[role="dialog"] {
                    padding: 1.05rem 1rem !important;
                }
                .save-status-wrap {
                    justify-content: flex-start;
                    margin-top: 6px;
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_save_status_badge(status_key: str) -> None:
    """Render the top-right save-status indicator pill."""
    label, bg_color, text_color = _SAVE_STATUS_STYLES.get(
        status_key, _SAVE_STATUS_STYLES["Saved"]
    )
    st.markdown(
        f"""
        <div class="save-status-wrap">
            <span class="save-status-pill" style="background:{bg_color}; color:{text_color};">
                &#9679; {escape(label)}
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_summary_cards(
    total_students: int,
    present_count: int,
    absent_count: int,
    attendance_pct: float,
    present_sub: str = "",
    absent_sub: str = "",
) -> None:
    """Render the 4 Attendance Summary cards at the top of the report."""
    pct_text = (
        f"{int(attendance_pct)}%"
        if float(attendance_pct).is_integer()
        else f"{attendance_pct:.1f}%"
    )
    st.markdown(
        f"""
        <div class="summary-grid">
            <div class="summary-card total">
                <div class="summary-label">Total Students</div>
                <div class="summary-value">{total_students}</div>
                <div class="summary-sub">Class roster</div>
            </div>
            <div class="summary-card present">
                <div class="summary-label">Present Students</div>
                <div class="summary-value">{present_count}</div>
                <div class="summary-sub">{escape(present_sub or 'Marked present')}</div>
            </div>
            <div class="summary-card absent">
                <div class="summary-label">Absent Students</div>
                <div class="summary-value">{absent_count}</div>
                <div class="summary-sub">{escape(absent_sub or 'Not present')}</div>
            </div>
            <div class="summary-card rate">
                <div class="summary-label">Attendance %</div>
                <div class="summary-value">{pct_text}</div>
                <div class="summary-sub">Overall rate</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def compute_summary_metrics(
    rows: list[dict], enrolled_count: int, is_single_date: bool = True
) -> dict:
    """Calculate Total Students, Present, Absent, and Attendance Percentage accurately."""
    present_rows = [r for r in rows if str(r.get("status", "")).lower() == "present"]
    absent_rows = [r for r in rows if str(r.get("status", "")).lower() == "absent"]

    unique_ids = {r.get("student_id") for r in rows if r.get("student_id") is not None}
    total_students = enrolled_count if enrolled_count > 0 else len(unique_ids)

    if is_single_date:
        present_count = len({r.get("student_id") for r in present_rows if r.get("student_id") is not None})
        absent_count = max(0, total_students - present_count) if total_students > 0 else len(absent_rows)
        denom = total_students if total_students > 0 else (present_count + absent_count)
        pct = round((present_count / denom) * 100, 1) if denom > 0 else 0.0
        return {
            "total_students": total_students,
            "present_count": present_count,
            "absent_count": absent_count,
            "attendance_pct": pct,
            "present_sub": f"of {total_students} student(s)",
            "absent_sub": "Not present",
        }

    present_count = len(present_rows)
    absent_count = len(absent_rows)
    denom = present_count + absent_count
    pct = round((present_count / denom) * 100, 1) if denom > 0 else 0.0
    unique_present = len({r.get("student_id") for r in present_rows if r.get("student_id") is not None})
    return {
        "total_students": total_students,
        "present_count": present_count,
        "absent_count": absent_count,
        "attendance_pct": pct,
        "present_sub": f"{unique_present} unique student(s)",
        "absent_sub": "Session absences",
    }


def _render_report_table(rows: list[dict]) -> None:
    """Render the 7-column Attendance Records table."""
    body_html = []
    for idx, row in enumerate(rows, start=1):
        sid = escape(str(row.get("student_id", "")))
        name = escape(str(row.get("name", "")))
        att_date = escape(str(row.get("date") or "—"))
        att_time = escape(str(row.get("attendance_time") or "—"))
        status = str(row.get("status", "Present"))
        method = str(row.get("method") or "—")

        if status.lower() == "absent":
            status_html = "<span class='report-status-absent'>&#10006; Absent</span>"
        else:
            status_html = f"<span class='report-status-present'>&#10004; {escape(status)}</span>"

        method_lower = method.lower()
        method_cls = "ai" if method_lower == "ai" else ("manual" if method_lower == "manual" else "")
        method_html = f"<span class='method-pill {method_cls}'>{escape(method)}</span>"

        body_html.append(
            f"<tr>"
            f"<td>{idx}</td>"
            f"<td><span class='report-id-pill'>{sid}</span></td>"
            f"<td><b>{name}</b></td>"
            f"<td>{att_date}</td>"
            f"<td>{att_time}</td>"
            f"<td>{status_html}</td>"
            f"<td>{method_html}</td>"
            f"</tr>"
        )

    st.markdown(
        f"""
        <div class="report-table-wrap">
            <table class="report-table">
                <thead>
                    <tr>
                        <th>Serial Number</th>
                        <th>Student ID</th>
                        <th>Student Name</th>
                        <th>Attendance Date</th>
                        <th>Attendance Time</th>
                        <th>Attendance Status</th>
                        <th>Attendance Method</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join(body_html)}
                </tbody>
            </table>
        </div>
        """,
        unsafe_allow_html=True,
    )


def build_attendance_csv_bytes(rows: list[dict], subject: dict | None) -> bytes:
    """Serialize deduplicated attendance rows to UTF-8 CSV bytes with full column headers."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Serial Number",
            "Student ID",
            "Student Name",
            "Subject",
            "Subject Code",
            "Section",
            "Attendance Date",
            "Attendance Time",
            "Attendance Status",
            "Attendance Method",
        ]
    )
    seen_keys = set()
    serial = 0
    for row in rows:
        sid = row.get("student_id", "")
        att_date = row.get("date", "")
        dedup_key = (sid, att_date)
        if dedup_key in seen_keys:
            continue
        seen_keys.add(dedup_key)
        serial += 1
        writer.writerow(
            [
                serial,
                sid,
                row.get("name", ""),
                subject.get("name", "") if subject else "",
                subject.get("subject_code", "") if subject else "",
                subject.get("section", "") if subject else "",
                att_date,
                row.get("attendance_time", "—"),
                row.get("status", "Present"),
                row.get("method", "—"),
            ]
        )
    return buf.getvalue().encode("utf-8")


def _filter_rows(rows: list[dict], query: str, status_filter: str = "All") -> list[dict]:
    """Filter report rows by name/ID search query and status."""
    q = (query or "").strip().lower()
    filtered = []
    for row in rows:
        if status_filter != "All" and str(row.get("status", "")).lower() != status_filter.lower():
            continue
        if q:
            name_match = q in str(row.get("name", "")).lower()
            id_match = q in str(row.get("student_id", "")).lower()
            if not (name_match or id_match):
                continue
        filtered.append(row)
    return filtered


def _get_teacher_subjects_list() -> list[dict]:
    teacher = st.session_state.get("teacher")
    if not teacher:
        return []
    try:
        return get_teacher_subjects(teacher["teacher_id"])
    except Exception:
        return []


def _resolve_active_subject(subjects: list[dict]) -> dict | None:
    analysis = st.session_state.get("attendance_analysis_result")
    if analysis and isinstance(analysis.get("subject"), dict):
        return analysis["subject"]
    selected = st.session_state.get("take_attendance_subject_select")
    if isinstance(selected, dict):
        return selected
    return subjects[0] if subjects else None


def _add_manual_student_to_pending(student: dict) -> None:
    analysis = st.session_state.get("attendance_analysis_result")
    if not analysis:
        return
    sid = student.get("student_id")
    if sid is None:
        return
    present = analysis.setdefault("present_students", [])
    if any(p.get("student_id") == sid for p in present):
        return
    present.append(
        {
            "student_id": sid,
            "name": student.get("name", f"Student {sid}"),
            "sources": ["Manual Entry"],
            "source_text": "Manual Entry",
            "attendance_time": datetime.now().astimezone().strftime("%I:%M %p"),
            "status": "Present",
            "method": "Manual",
        }
    )
    present.sort(key=lambda r: str(r.get("student_id", "")))
    analysis["saved"] = False
    st.session_state["report_save_status"] = "Unsaved Changes"


def _remove_student_from_pending(student_id) -> None:
    analysis = st.session_state.get("attendance_analysis_result")
    if not analysis:
        return
    analysis["present_students"] = [
        p for p in analysis.get("present_students", []) if p.get("student_id") != student_id
    ]
    analysis["saved"] = False
    st.session_state["report_save_status"] = "Unsaved Changes"


def _on_mark_saved_present(subject: dict, filter_date: str) -> None:
    stu = st.session_state.get("saved_edit_mark_present_select")
    if not stu or not subject or not filter_date:
        return
    st.session_state["report_save_status"] = "Saving..."
    try:
        save_confirmed_attendance(
            [stu], subject, attendance_date=filter_date, default_method="Manual"
        )
        st.session_state["report_save_status"] = "Saved"
        st.session_state["saved_edit_feedback"] = (
            "success",
            f"Marked {stu['name']} as Present for {filter_date}.",
        )
    except Exception as exc:
        st.session_state["report_save_status"] = "Save Failed"
        st.session_state["saved_edit_feedback"] = (
            "error",
            f"Could not update record: {exc}",
        )


def _on_remove_saved_record(subject: dict, filter_date: str) -> None:
    stu = st.session_state.get("saved_edit_remove_select")
    if not stu or not subject or not filter_date:
        return
    st.session_state["report_save_status"] = "Saving..."
    try:
        delete_attendance_record(stu["student_id"], subject, filter_date)
        st.session_state["report_save_status"] = "Saved"
        st.session_state["saved_edit_feedback"] = (
            "info",
            f"Removed attendance record for {stu['name']} on {filter_date}.",
        )
    except Exception as exc:
        st.session_state["report_save_status"] = "Save Failed"
        st.session_state["saved_edit_feedback"] = (
            "error",
            f"Could not remove record: {exc}",
        )


def _inject_calendar_date_logic(session_start: date) -> None:
    """Enable all dates in [session_start, system_today], including adjacent-month days."""
    min_key = session_start.year * 10000 + session_start.month * 100 + session_start.day
    components.html(
        f"""
        <script>
        (function () {{
            let parentWin, parentDoc;
            try {{
                parentWin = window.parent;
                parentDoc = parentWin.document;
            }} catch (e) {{
                return;
            }}

            parentWin.__snapClassMinDateKey = {min_key};

            const MONTHS = {{
                january: 1, jan: 1,
                february: 2, feb: 2,
                march: 3, mar: 3,
                april: 4, apr: 4,
                may: 5,
                june: 6, jun: 6,
                july: 7, jul: 7,
                august: 8, aug: 8,
                september: 9, sep: 9, sept: 9,
                october: 10, oct: 10,
                november: 11, nov: 11,
                december: 12, dec: 12
            }};

            function getTodayParts() {{
                const now = new Date();
                const y = now.getFullYear();
                const m = now.getMonth() + 1;
                const d = now.getDate();
                return {{ y, m, d, key: y * 10000 + m * 100 + d }};
            }}

            function parseHeaderYearMonth(cal) {{
                const header = cal.querySelector('[data-baseweb="calendar-header"]') || cal;
                const candidates = header.querySelectorAll('button, [aria-live], span, div');
                let month = null;
                let year = null;
                for (const el of candidates) {{
                    if (el.closest('[role="grid"]')) continue;
                    const txt = (el.textContent || '').trim();
                    if (!txt || txt.length > 40) continue;
                    if (month === null) {{
                        const mMatch = txt.match(/\\b(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\\b/i);
                        if (mMatch) {{
                            month = MONTHS[mMatch[1].toLowerCase()];
                        }}
                    }}
                    if (year === null) {{
                        const yMatch = txt.match(/\\b(19\\d{{2}}|20\\d{{2}})\\b/);
                        if (yMatch) {{
                            year = parseInt(yMatch[1], 10);
                        }}
                    }}
                    if (month !== null && year !== null) break;
                }}
                return (month !== null && year !== null) ? {{ year, month }} : null;
            }}

            function parseCellDate(cell) {{
                const label = cell.getAttribute('aria-label') || '';
                if (!label) return null;
                let match = label.match(/\\b(January|February|March|April|May|June|July|August|September|October|November|December)\\s+(\\d{{1,2}})(?:st|nd|rd|th)?(?:,)?\\s+(\\d{{4}})\\b/i);
                if (match) {{
                    return {{
                        year: parseInt(match[3], 10),
                        month: MONTHS[match[1].toLowerCase()],
                        day: parseInt(match[2], 10),
                    }};
                }}
                match = label.match(/\\b(\\d{{1,2}})(?:st|nd|rd|th)?\\s+(January|February|March|April|May|June|July|August|September|October|November|December)(?:,)?\\s+(\\d{{4}})\\b/i);
                if (match) {{
                    return {{
                        year: parseInt(match[3], 10),
                        month: MONTHS[match[2].toLowerCase()],
                        day: parseInt(match[1], 10),
                    }};
                }}
                return null;
            }}

            function prevMonth(y, m) {{
                return m === 1 ? {{ year: y - 1, month: 12 }} : {{ year: y, month: m - 1 }};
            }}

            function nextMonth(y, m) {{
                return m === 12 ? {{ year: y + 1, month: 1 }} : {{ year: y, month: m + 1 }};
            }}

            let isSyncing = false;

            function syncCalendar(cal) {{
                const disp = parseHeaderYearMonth(cal);
                const cells = Array.from(cal.querySelectorAll('[role="gridcell"]'));
                if (!cells.length) return;

                const today = getTodayParts();
                const minAllowedKey = Number(parentWin.__snapClassMinDateKey || 20000101);
                let firstOneIdx = -1;
                let daysInDisplayedMonth = 31;
                if (disp) {{
                    daysInDisplayedMonth = new Date(disp.year, disp.month, 0).getDate();
                    for (let i = 0; i < cells.length; i++) {{
                        if ((cells[i].textContent || '').trim() === '1') {{
                            firstOneIdx = i;
                            break;
                        }}
                    }}
                }}

                cells.forEach((cell, idx) => {{
                    let parsed = parseCellDate(cell);
                    if (!parsed && disp && firstOneIdx !== -1) {{
                        const dayNum = parseInt((cell.textContent || '').trim(), 10);
                        if (!isNaN(dayNum)) {{
                            if (idx < firstOneIdx) {{
                                const pm = prevMonth(disp.year, disp.month);
                                parsed = {{ year: pm.year, month: pm.month, day: dayNum }};
                            }} else if (idx >= firstOneIdx + daysInDisplayedMonth) {{
                                const nm = nextMonth(disp.year, disp.month);
                                parsed = {{ year: nm.year, month: nm.month, day: dayNum }};
                            }} else {{
                                parsed = {{ year: disp.year, month: disp.month, day: dayNum }};
                            }}
                        }}
                    }}
                    if (!parsed) return;

                    const cellKey = parsed.year * 10000 + parsed.month * 100 + parsed.day;
                    const cellYM = parsed.year * 100 + parsed.month;
                    const dispYM = disp ? (disp.year * 100 + disp.month) : cellYM;

                    cell.dataset.scDateKey = String(cellKey);
                    cell.dataset.scYear = String(parsed.year);
                    cell.dataset.scMonth = String(parsed.month);

                    if (cellKey >= minAllowedKey && cellKey <= today.key) {{
                        cell.removeAttribute('disabled');
                        cell.setAttribute('aria-disabled', 'false');
                        cell.setAttribute('tabindex', '0');
                        cell.dataset.scClickable = 'true';
                        delete cell.dataset.scDisabled;

                        if (cellYM < dispYM) {{
                            cell.dataset.scNavDir = 'prev';
                        }} else if (cellYM > dispYM) {{
                            cell.dataset.scNavDir = 'next';
                        }} else {{
                            cell.dataset.scNavDir = 'current';
                        }}

                        if (cellYM !== dispYM && cell.getAttribute('aria-selected') !== 'true') {{
                            cell.style.color = '#334155';
                            cell.style.opacity = '1';
                        }} else if (cellYM === dispYM && cell.getAttribute('aria-selected') !== 'true') {{
                            cell.style.color = '';
                            cell.style.opacity = '1';
                        }}
                        const innerBtn = cell.querySelector('button');
                        if (innerBtn) {{
                            innerBtn.removeAttribute('disabled');
                            innerBtn.setAttribute('aria-disabled', 'false');
                            innerBtn.style.pointerEvents = 'auto';
                        }}
                    }} else {{
                        cell.dataset.scNavDir = 'disabled';
                        cell.dataset.scDisabled = 'true';
                        delete cell.dataset.scClickable;
                        cell.setAttribute('aria-disabled', 'true');
                    }}
                }});
            }}

            function syncAllCalendars() {{
                if (isSyncing) return;
                isSyncing = true;
                try {{
                    const cals = parentDoc.querySelectorAll('[data-baseweb="calendar"]');
                    cals.forEach(syncCalendar);
                }} finally {{
                    isSyncing = false;
                }}
            }}

            function selectAdjacentDate(cal, targetKey, navDir) {{
                const navBtn = navDir === 'prev'
                    ? cal.querySelector('button[aria-label*="Previous" i]')
                    : cal.querySelector('button[aria-label*="Next" i]');
                if (!navBtn) return;

                navBtn.click();

                let attempts = 0;
                function waitAndPick() {{
                    attempts += 1;
                    const activeCal = parentDoc.querySelector('[data-baseweb="calendar"]');
                    if (!activeCal) return;
                    syncCalendar(activeCal);
                    const targetCell = activeCal.querySelector(
                        `[role="gridcell"][data-sc-date-key="${{targetKey}}"][data-sc-nav-dir="current"]`
                    );
                    if (targetCell) {{
                        targetCell.click();
                        return;
                    }}
                    if (attempts < 30) {{
                        parentWin.requestAnimationFrame(waitAndPick);
                    }}
                }}
                parentWin.requestAnimationFrame(waitAndPick);
            }}

            if (!parentWin.__snapClassCalendarLogicAttached) {{
                parentWin.__snapClassCalendarLogicAttached = true;

                parentDoc.addEventListener('click', function (e) {{
                    const cal = e.target && e.target.closest ? e.target.closest('[data-baseweb="calendar"]') : null;
                    if (!cal) return;
                    const cell = e.target.closest('[role="gridcell"]');
                    if (!cell) return;

                    syncCalendar(cal);
                    const today = getTodayParts();
                    const minAllowedKey = Number(parentWin.__snapClassMinDateKey || 20000101);
                    const cellKey = parseInt(cell.dataset.scDateKey || '0', 10);
                    const navDir = cell.dataset.scNavDir;

                    if (!cellKey || cellKey < minAllowedKey || cellKey > today.key || navDir === 'disabled') {{
                        e.preventDefault();
                        e.stopPropagation();
                        return;
                    }}

                    if (navDir === 'prev' || navDir === 'next') {{
                        e.preventDefault();
                        e.stopPropagation();
                        selectAdjacentDate(cal, String(cellKey), navDir);
                    }}
                }}, true);

                const observer = new parentWin.MutationObserver(function () {{
                    syncAllCalendars();
                }});
                observer.observe(parentDoc.body, {{
                    childList: true,
                    subtree: true,
                    attributes: true,
                    attributeFilter: ['aria-label', 'aria-disabled']
                }});
            }}

            syncAllCalendars();
        }})();
        </script>
        """,
        height=0,
    )


def _render_saved_records_view(subjects: list[dict], default_subject: dict | None) -> None:
    """Render saved Supabase attendance report with summary cards, date/range picker, 7-col table, and CSV."""
    if not subjects:
        st.info("Please create a subject first to view attendance records.")
        if st.button("Close", type="secondary", width="stretch", key="close_no_sub_saved_btn"):
            st.rerun()
        return

    default_idx = 0
    if default_subject:
        for i, sub in enumerate(subjects):
            if (
                sub.get("subject_code") == default_subject.get("subject_code")
                and sub.get("section") == default_subject.get("section")
            ):
                default_idx = i
                break

    today = date.today()
    f_col1, f_col2 = st.columns([1.6, 1.2], vertical_alignment="bottom")
    with f_col1:
        chosen_subject = st.selectbox(
            "Subject",
            options=subjects,
            index=default_idx,
            format_func=lambda s: f"{s['name']} ({s['subject_code']} · Sec {s['section']})",
            key="saved_reports_subject_select",
        )
    with f_col2:
        date_mode = st.selectbox(
            "Date Filter Mode",
            options=["Single Date", "Date Range", "All Session Dates"],
            key="saved_reports_date_mode",
        )

    session_start = get_academic_session_start(chosen_subject)
    # Check earliest log date so historical logs are always reachable
    session_probe = get_subject_attendance_history(chosen_subject)
    if session_probe.get("session_start"):
        try:
            probed = date.fromisoformat(session_probe["session_start"])
            if probed <= today:
                session_start = probed
        except Exception:
            pass

    start_date_str = None
    end_date_str = None
    is_single_date = True
    single_date_iso = None

    if date_mode == "Single Date":
        if "saved_reports_date_picker" not in st.session_state:
            st.session_state["saved_reports_date_picker"] = today
        elif isinstance(st.session_state["saved_reports_date_picker"], date):
            if st.session_state["saved_reports_date_picker"] > today:
                st.session_state["saved_reports_date_picker"] = today
            elif st.session_state["saved_reports_date_picker"] < session_start:
                st.session_state["saved_reports_date_picker"] = session_start

        picked_date = st.date_input(
            f"Attendance Date (Session starts {session_start.isoformat()})",
            min_value=session_start,
            max_value=today,
            key="saved_reports_date_picker",
        )
        if picked_date > today:
            picked_date = today
        if picked_date < session_start:
            picked_date = session_start
        single_date_iso = picked_date.isoformat()
        start_date_str = single_date_iso
        end_date_str = single_date_iso
        is_single_date = True
    elif date_mode == "Date Range":
        default_range_start = max(session_start, today - timedelta(days=6))
        if "saved_reports_date_range" not in st.session_state:
            st.session_state["saved_reports_date_range"] = (default_range_start, today)
        else:
            existing_range = st.session_state["saved_reports_date_range"]
            if isinstance(existing_range, tuple) and len(existing_range) == 2:
                rs, re_ = existing_range
                rs = min(max(rs, session_start), today)
                re_ = min(max(re_, session_start), today)
                if rs > re_:
                    rs, re_ = re_, rs
                st.session_state["saved_reports_date_range"] = (rs, re_)

        picked_range = st.date_input(
            f"Attendance Date Range (Session starts {session_start.isoformat()})",
            min_value=session_start,
            max_value=today,
            key="saved_reports_date_range",
        )
        if isinstance(picked_range, tuple) and len(picked_range) == 2:
            r_start, r_end = picked_range
        elif isinstance(picked_range, tuple) and len(picked_range) == 1:
            r_start = r_end = picked_range[0]
        else:
            r_start = r_end = picked_range
        r_start = min(max(r_start, session_start), today)
        r_end = min(max(r_end, session_start), today)
        if r_start > r_end:
            r_start, r_end = r_end, r_start
        start_date_str = r_start.isoformat()
        end_date_str = r_end.isoformat()
        is_single_date = start_date_str == end_date_str
        if is_single_date:
            single_date_iso = start_date_str
    else:
        start_date_str = session_start.isoformat()
        end_date_str = today.isoformat()
        is_single_date = False

    with st.spinner("Loading attendance records..."):
        history = get_subject_attendance_history(
            chosen_subject,
            start_date=start_date_str,
            end_date=end_date_str,
        )

    today_iso = today.isoformat()
    all_rows = [
        r for r in history["records"] if not r.get("date") or r.get("date") <= today_iso
    ]
    metrics = compute_summary_metrics(
        all_rows, history["enrolled_count"], is_single_date=is_single_date
    )

    _render_summary_cards(
        total_students=metrics["total_students"],
        present_count=metrics["present_count"],
        absent_count=metrics["absent_count"],
        attendance_pct=metrics["attendance_pct"],
        present_sub=metrics["present_sub"],
        absent_sub=metrics["absent_sub"],
    )

    range_label = (
        single_date_iso
        if is_single_date
        else f"{start_date_str} to {end_date_str}"
    )
    st.markdown(
        f"""
        <div class="report-meta-bar">
            <span class="report-meta-pill">Academic Session Start: {escape(session_start.isoformat())}</span>
            <span class="report-meta-pill">Viewing: {escape(str(range_label))}</span>
            <span class="report-meta-pill">Records Shown: {len(all_rows)}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    s_col1, s_col2 = st.columns([2, 1], vertical_alignment="bottom")
    with s_col1:
        search_q = st.text_input(
            "Search student",
            placeholder="Search by student name or ID...",
            key="saved_reports_search",
        )
    with s_col2:
        status_opt = st.selectbox(
            "Attendance Status",
            options=["All", "Present", "Absent"],
            key="saved_reports_status_filter",
        )

    filtered_rows = _filter_rows(all_rows, search_q, status_opt)

    if filtered_rows:
        _render_report_table(filtered_rows)
    else:
        st.markdown(
            '<div class="report-empty-box">No attendance records match the selected date/range or search filters.</div>',
            unsafe_allow_html=True,
        )

    if is_single_date and single_date_iso and chosen_subject:
        edit_msg = st.session_state.pop("saved_edit_feedback", None)
        if edit_msg:
            lvl, text = edit_msg
            if lvl == "success":
                st.success(text)
            elif lvl == "info":
                st.info(text)
            else:
                st.error(text)

        with st.expander("Manual Attendance Correction"):
            absent_students = [r for r in all_rows if r.get("status") == "Absent"]
            present_students = [r for r in all_rows if r.get("status") == "Present"]

            ed_col1, ed_col2 = st.columns(2, gap="medium")
            with ed_col1:
                if absent_students:
                    st.selectbox(
                        "Mark Absent Student Present",
                        options=absent_students,
                        format_func=lambda r: f"{r['name']} (ID: {r['student_id']})",
                        key="saved_edit_mark_present_select",
                    )
                    st.button(
                        "Mark Present",
                        type="primary",
                        width="stretch",
                        key="saved_edit_mark_present_btn",
                        on_click=_on_mark_saved_present,
                        args=(chosen_subject, single_date_iso),
                    )
                else:
                    st.caption("No absent students to mark present for this date.")

            with ed_col2:
                if present_students:
                    st.selectbox(
                        "Remove Present Record",
                        options=present_students,
                        format_func=lambda r: f"{r['name']} (ID: {r['student_id']})",
                        key="saved_edit_remove_select",
                    )
                    st.button(
                        "Remove Record",
                        type="secondary",
                        width="stretch",
                        key="saved_edit_remove_btn",
                        on_click=_on_remove_saved_record,
                        args=(chosen_subject, single_date_iso),
                    )
                else:
                    st.caption("No present records to remove for this date.")

    act_col1, act_col2 = st.columns(2, gap="medium")
    with act_col1:
        csv_bytes = build_attendance_csv_bytes(filtered_rows, chosen_subject)
        file_tag = single_date_iso if is_single_date else f"{start_date_str}_to_{end_date_str}"
        st.download_button(
            "Download CSV",
            data=csv_bytes,
            file_name=f"attendance_{chosen_subject.get('subject_code', 'class')}_{file_tag}.csv",
            mime="text/csv",
            type="primary",
            width="stretch",
            icon=":material/download:",
            disabled=not filtered_rows,
            key="download_saved_csv_btn",
        )
    with act_col2:
        if st.button("Close", type="secondary", width="stretch", key="close_saved_reports_btn"):
            st.rerun()

    _inject_calendar_date_logic(session_start)


def _set_report_view(view_name: str) -> None:
    st.session_state["attendance_report_view"] = view_name


@st.dialog("Attendance Reports", width="large")
def attendance_reports_dialog() -> None:
    """Centered Attendance Reports modal with summary cards, 7-col table, and save-status indicator."""
    _apply_attendance_reports_css()

    subjects = _get_teacher_subjects_list()
    analysis = st.session_state.get("attendance_analysis_result")
    active_subject = _resolve_active_subject(subjects)

    # Determine effective save-status indicator
    if st.session_state.get("is_saving_attendance"):
        save_status = "Saving..."
    elif st.session_state.get("report_save_status") == "Save Failed":
        save_status = "Save Failed"
    elif analysis and not analysis.get("saved"):
        save_status = "Unsaved Changes"
    else:
        save_status = st.session_state.get("report_save_status") or "Saved"
        if save_status == "Unsaved Changes" and not analysis:
            save_status = "Saved"

    sub_col, status_col = st.columns([2.4, 1], vertical_alignment="center")
    with sub_col:
        st.markdown(
            '<p class="report-subtitle">Please review attendance before confirming.</p>',
            unsafe_allow_html=True,
        )
    with status_col:
        _render_save_status_badge(save_status)

    if analysis:
        default_view = st.session_state.get("attendance_report_view", "pending")
        nav_col1, nav_col2 = st.columns(2, gap="small")
        with nav_col1:
            st.button(
                "Pending Scan Report",
                type="primary" if default_view == "pending" else "tertiary",
                width="stretch",
                key="report_view_pending_btn",
                on_click=_set_report_view,
                args=("pending",),
            )
        with nav_col2:
            st.button(
                "Attendance History & Filter",
                type="primary" if default_view == "history" else "tertiary",
                width="stretch",
                key="report_view_history_btn",
                on_click=_set_report_view,
                args=("history",),
            )
    else:
        default_view = "history"

    if default_view == "history":
        _render_saved_records_view(subjects, active_subject)
        return

    # Pending Scan Report view
    active_date = (
        analysis.get("attendance_date")
        if analysis and analysis.get("attendance_date")
        else date.today().isoformat()
    )
    subject_label = (
        f"{active_subject.get('name', '')} ({active_subject.get('subject_code', '')} · Sec {active_subject.get('section', '')})"
        if active_subject
        else "No subject selected"
    )

    present_students = analysis.get("present_students") or []
    present_by_id = {}
    for stu in present_students:
        sid = stu.get("student_id")
        if sid is not None and sid not in present_by_id:
            present_by_id[sid] = {
                "student_id": sid,
                "name": stu.get("name", f"Student {sid}"),
                "date": active_date,
                "attendance_time": stu.get("attendance_time") or analysis.get("attendance_time") or "—",
                "status": "Present",
                "method": stu.get("method") or "AI",
                "sources": stu.get("sources", []),
                "source_text": stu.get("source_text", ""),
            }

    enrolled_pool = get_subject_enrolled_students(active_subject) if active_subject else []
    enrolled_ids = {s["student_id"] for s in enrolled_pool if s.get("student_id") is not None}

    combined_rows = list(present_by_id.values())
    for stu in enrolled_pool:
        sid = stu.get("student_id")
        if sid is not None and sid not in present_by_id:
            combined_rows.append(
                {
                    "student_id": sid,
                    "name": stu.get("name", f"Student {sid}"),
                    "date": active_date,
                    "attendance_time": "—",
                    "status": "Absent",
                    "method": "—",
                }
            )
    combined_rows.sort(key=lambda r: str(r.get("student_id", "")))

    total_students = len(enrolled_ids | set(present_by_id.keys()))
    metrics = compute_summary_metrics(
        combined_rows, total_students, is_single_date=True
    )

    _render_summary_cards(
        total_students=metrics["total_students"],
        present_count=metrics["present_count"],
        absent_count=metrics["absent_count"],
        attendance_pct=metrics["attendance_pct"],
        present_sub=metrics["present_sub"],
        absent_sub=metrics["absent_sub"],
    )

    unidentified = int(analysis.get("unidentified_faces", 0))
    total_photos = int(analysis.get("total_photos", 0))
    warn_pill = (
        f'<span class="report-warn-pill">Unidentified Faces Excluded: {unidentified}</span>'
        if unidentified > 0
        else ""
    )
    st.markdown(
        f"""
        <div class="report-meta-bar">
            <span class="report-meta-pill">Subject: {escape(subject_label)}</span>
            <span class="report-meta-pill">Date: {escape(active_date)}</span>
            <span class="report-meta-pill">Photos Scanned: {total_photos}</span>
            {warn_pill}
        </div>
        """,
        unsafe_allow_html=True,
    )

    f_col1, f_col2 = st.columns([2, 1], vertical_alignment="bottom")
    with f_col1:
        search_pending = st.text_input(
            "Search student",
            placeholder="Search by student name or ID...",
            key="pending_reports_search",
        )
    with f_col2:
        status_pending = st.selectbox(
            "Attendance Status",
            options=["All", "Present", "Absent"],
            key="pending_reports_status_filter",
        )

    filtered_pending = _filter_rows(combined_rows, search_pending, status_pending)

    if filtered_pending:
        _render_report_table(filtered_pending)
    else:
        st.markdown(
            '<div class="report-empty-box">No attendance records match your search or status filter.</div>',
            unsafe_allow_html=True,
        )

    if active_subject:
        with st.expander("Manual Adjustments (Add Missed / Remove Student)"):
            missing_students = [
                s for s in enrolled_pool if s.get("student_id") not in present_by_id
            ]

            adj_col1, adj_col2 = st.columns(2, gap="medium")
            with adj_col1:
                if missing_students:
                    add_stu = st.selectbox(
                        "Add Missed Enrolled Student",
                        options=missing_students,
                        format_func=lambda s: f"{s['name']} (ID: {s['student_id']})",
                        key="pending_add_student_select",
                    )
                    st.button(
                        "Add to Present List",
                        type="primary",
                        width="stretch",
                        key="pending_add_student_btn",
                        on_click=_add_manual_student_to_pending,
                        args=(add_stu,),
                    )
                else:
                    st.caption("All enrolled students are already marked Present.")

            with adj_col2:
                if present_students:
                    rem_stu = st.selectbox(
                        "Remove Student from Present List",
                        options=present_students,
                        format_func=lambda s: f"{s['name']} (ID: {s['student_id']})",
                        key="pending_remove_student_select",
                    )
                    st.button(
                        "Remove from Present",
                        type="secondary",
                        width="stretch",
                        key="pending_remove_student_btn",
                        on_click=_remove_student_from_pending,
                        args=(rem_stu["student_id"],),
                    )
                else:
                    st.caption("No students currently marked Present.")

    if combined_rows and active_subject:
        csv_pending = build_attendance_csv_bytes(filtered_pending or combined_rows, active_subject)
        st.download_button(
            "Download CSV Report",
            data=csv_pending,
            file_name=f"attendance_report_{active_subject.get('subject_code', 'class')}_{active_date}.csv",
            mime="text/csv",
            type="tertiary",
            width="stretch",
            icon=":material/download:",
            key="download_pending_csv_btn",
        )

    st.divider()
    btn_col1, btn_col2 = st.columns(2, gap="medium")
    with btn_col1:
        if st.button(
            "Discard",
            type="secondary",
            width="stretch",
            icon=":material/close:",
            key="attendance_report_discard_btn",
        ):
            st.session_state.pop("attendance_analysis_result", None)
            st.session_state["report_save_status"] = "Saved"
            st.session_state["teacher_attendance_toast"] = (
                "info",
                "Unconfirmed attendance report discarded. Saved records were not modified.",
            )
            st.rerun()

    with btn_col2:
        already_saved = bool(analysis.get("saved"))
        is_saving = bool(st.session_state.get("is_saving_attendance"))
        confirm_disabled = (not present_students) or already_saved or is_saving

        if st.button(
            "Confirm & Save",
            type="primary",
            width="stretch",
            icon=":material/check_circle:",
            disabled=confirm_disabled,
            key="attendance_report_confirm_btn",
        ):
            if not active_subject:
                st.session_state["report_save_status"] = "Save Failed"
                st.error("No subject is selected for this attendance report.")
            else:
                st.session_state["is_saving_attendance"] = True
                st.session_state["report_save_status"] = "Saving..."
                try:
                    with st.spinner("Saving confirmed attendance to Supabase..."):
                        result = save_confirmed_attendance(
                            present_students,
                            active_subject,
                            attendance_date=active_date,
                        )
                    saved_cnt = result["saved_count"]
                    skipped_cnt = result["skipped_duplicates"]
                    analysis["saved"] = True
                    st.session_state["report_save_status"] = "Saved"
                    st.session_state.pop("attendance_analysis_result", None)

                    if saved_cnt > 0 and skipped_cnt > 0:
                        msg = (
                            f"Saved attendance for {saved_cnt} student(s) on {active_date} "
                            f"({skipped_cnt} already recorded today)."
                        )
                    elif saved_cnt > 0:
                        msg = (
                            f"Attendance confirmed and saved for {saved_cnt} student(s) "
                            f"in {active_subject['name']} ({active_date})."
                        )
                    else:
                        msg = (
                            f"All {skipped_cnt} student(s) already have attendance saved "
                            f"for {active_subject['name']} on {active_date}."
                        )

                    st.session_state["teacher_attendance_toast"] = ("success", msg)
                    st.rerun()
                except Exception as exc:
                    st.session_state["report_save_status"] = "Save Failed"
                    st.error(f"Failed to save attendance: {exc}")
                finally:
                    st.session_state["is_saving_attendance"] = False

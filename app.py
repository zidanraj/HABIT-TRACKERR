import calendar
import datetime
import json
import os
from flask import Flask, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "habit_tracker_personal_3d_secret")

DATA_FILE = "habit_data.json"


def today_str():
    return datetime.date.today().isoformat()


def now_time_str():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def current_ym():
    t = datetime.date.today()
    return f"{t.year:04d}-{t.month:02d}"


def current_week_key(d_iso=None):
    try:
        d = datetime.date.fromisoformat(d_iso) if d_iso else datetime.date.today()
    except ValueError:
        d = datetime.date.today()
    iso_year, iso_week, _ = d.isocalendar()
    return f"{iso_year:04d}-W{iso_week:02d}"


def format_duration(seconds):
    sec = max(0, int(seconds or 0))
    hrs = sec // 3600
    mins = (sec % 3600) // 60
    if hrs > 0:
        return f"{hrs}h {mins}m"
    return f"{mins}m"


def calc_streak(completed_dates, ref_date_str):
    date_set = set(completed_dates or [])
    try:
        cur = datetime.date.fromisoformat(ref_date_str)
    except ValueError:
        cur = datetime.date.today()
    streak = 0
    while cur.isoformat() in date_set:
        streak += 1
        cur -= datetime.timedelta(days=1)
    return streak


def default_data():
    t_str = today_str()
    ym = current_ym()
    wk = current_week_key(t_str)
    return {
        "habits": [
            {"id": "h1", "name": "Deep Study", "emoji": "📚", "completed_dates": [t_str]},
            {"id": "h2", "name": "Workout", "emoji": "💪", "completed_dates": []},
            {"id": "h3", "name": "Hydration", "emoji": "💧", "completed_dates": [t_str]},
        ],
        "todos": {
            "daily": [
                {"id": "td1", "text": "Finish 2 chapters revision", "emoji": "📖", "priority": "High", "done": False, "period_key": t_str},
                {"id": "td2", "text": "Push code updates to GitHub", "emoji": "🚀", "priority": "Medium", "done": True, "period_key": t_str},
            ],
            "weekly": [
                {"id": "tw1", "text": "Complete full weekly mock test", "emoji": "🎯", "priority": "High", "done": False, "period_key": wk},
                {"id": "tw2", "text": "Clean & organize project folders", "emoji": "🗂️", "priority": "Low", "done": False, "period_key": wk},
            ],
            "monthly": [
                {"id": "tm1", "text": "Maintain 85%+ habit consistency", "emoji": "🔥", "priority": "High", "done": False, "period_key": ym},
                {"id": "tm2", "text": "Ship 2 complete build projects", "emoji": "⚡", "priority": "Medium", "done": False, "period_key": ym},
            ],
        },
        "timetables": [
            {
                "id": "tt1",
                "title": "Daily Routine",
                "slots": [
                    {"id": "s1", "time": "06:30 - 08:30", "subject": "Study Block", "note": "Focus & Revision"},
                    {"id": "s2", "time": "17:00 - 18:15", "subject": "Training", "note": "Strength & Mobility"},
                ],
            }
        ],
        "focus": {
            "tags": [
                {"name": "Study", "color": "#facc15"},
                {"name": "Work", "color": "#3b82f6"},
                {"name": "Untagged", "color": "#9ca3af"},
            ],
            "active_tag": "Study",
            "session_label": "Night Study",
            "daily_sec": {t_str: 0},
            "weekly_sec": {wk: 0},
            "monthly_sec": {ym: 0},
            "logs": [],
        },
    }


def sanitize_data(raw):
    base = default_data()
    if not isinstance(raw, dict):
        return base

    # Support previous multi-user store format if migrating
    if "workspaces" in raw and isinstance(raw["workspaces"], dict) and raw["workspaces"]:
        first_ws = next(iter(raw["workspaces"].values()))
        if isinstance(first_ws, dict):
            raw = first_ws

    habits = raw.get("habits") if isinstance(raw.get("habits"), list) else base["habits"]
    clean_habits = []
    for idx, h in enumerate(habits):
        if isinstance(h, dict):
            clean_habits.append({
                "id": str(h.get("id") or f"h_{idx}"),
                "name": str(h.get("name") or "Habit"),
                "emoji": str(h.get("emoji") or "🔥"),
                "completed_dates": list(h.get("completed_dates") or []),
            })

    todos_raw = raw.get("todos") if isinstance(raw.get("todos"), dict) else base["todos"]
    clean_todos = {}
    for scope in ("daily", "weekly", "monthly"):
        items = todos_raw.get(scope) if isinstance(todos_raw.get(scope), list) else []
        scope_list = []
        for idx, item in enumerate(items):
            if isinstance(item, dict):
                prio = item.get("priority") or "Medium"
                if prio not in ("High", "Medium", "Low"):
                    prio = "Medium"
                scope_list.append({
                    "id": str(item.get("id") or f"t_{scope}_{idx}"),
                    "text": str(item.get("text") or "Task"),
                    "emoji": str(item.get("emoji") or "✅"),
                    "priority": prio,
                    "done": bool(item.get("done", False)),
                    "period_key": str(item.get("period_key") or ""),
                })
        clean_todos[scope] = scope_list

    tt_raw = raw.get("timetables") if isinstance(raw.get("timetables"), list) else base["timetables"]
    clean_tt = []
    for idx, t in enumerate(tt_raw):
        if isinstance(t, dict):
            slots_raw = t.get("slots") if isinstance(t.get("slots"), list) else []
            clean_slots = []
            for s_idx, s in enumerate(slots_raw):
                if isinstance(s, dict):
                    clean_slots.append({
                        "id": str(s.get("id") or f"s_{idx}_{s_idx}"),
                        "time": str(s.get("time") or ""),
                        "subject": str(s.get("subject") or ""),
                        "note": str(s.get("note") or ""),
                    })
            clean_tt.append({
                "id": str(t.get("id") or f"tt_{idx}"),
                "title": str(t.get("title") or "Custom Timetable"),
                "slots": clean_slots,
            })

    focus_raw = raw.get("focus") if isinstance(raw.get("focus"), dict) else {}
    tags = focus_raw.get("tags") if isinstance(focus_raw.get("tags"), list) and focus_raw.get("tags") else base["focus"]["tags"]
    clean_focus = {
        "tags": tags,
        "active_tag": str(focus_raw.get("active_tag") or "Study"),
        "session_label": str(focus_raw.get("session_label") or "Night Study"),
        "daily_sec": dict(focus_raw.get("daily_sec") or {}),
        "weekly_sec": dict(focus_raw.get("weekly_sec") or {}),
        "monthly_sec": dict(focus_raw.get("monthly_sec") or {}),
        "logs": list(focus_raw.get("logs") or []),
    }

    return {
        "habits": clean_habits,
        "todos": clean_todos,
        "timetables": clean_tt,
        "focus": clean_focus,
    }


def load_data():
    if not os.path.exists(DATA_FILE):
        data = default_data()
        save_data(data)
        return data
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        clean = sanitize_data(raw)
        save_data(clean)
        return clean
    except Exception:
        data = default_data()
        save_data(data)
        return data


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_focus_summary(data):
    focus = data.get("focus") or {}
    t_str = today_str()
    wk = current_week_key(t_str)
    ym = current_ym()

    d_sec = int((focus.get("daily_sec") or {}).get(t_str, 0))
    w_sec = int((focus.get("weekly_sec") or {}).get(wk, 0))
    m_sec = int((focus.get("monthly_sec") or {}).get(ym, 0))

    return {
        "daily_sec": d_sec,
        "weekly_sec": w_sec,
        "monthly_sec": m_sec,
        "daily_fmt": format_duration(d_sec),
        "weekly_fmt": format_duration(w_sec),
        "monthly_fmt": format_duration(m_sec),
        "active_tag": focus.get("active_tag", "Study"),
        "session_label": focus.get("session_label", "Night Study"),
        "tags": focus.get("tags", []),
    }


def add_focus_seconds(data, delta_sec):
    focus = data.setdefault("focus", {})
    t_str = today_str()
    wk = current_week_key(t_str)
    ym = current_ym()

    d_map = focus.setdefault("daily_sec", {})
    w_map = focus.setdefault("weekly_sec", {})
    m_map = focus.setdefault("monthly_sec", {})

    d_map[t_str] = max(0, int(d_map.get(t_str, 0)) + delta_sec)
    w_map[wk] = max(0, int(w_map.get(wk, 0)) + delta_sec)
    m_map[ym] = max(0, int(m_map.get(ym, 0)) + delta_sec)


def compute_habit_stats(habits, ym_str, selected_date_str):
    year, month = map(int, ym_str.split("-"))
    _, num_days = calendar.monthrange(year, month)

    try:
        sel_date = datetime.date.fromisoformat(selected_date_str)
    except ValueError:
        sel_date = datetime.date.today()

    start_of_week = sel_date - datetime.timedelta(days=sel_date.weekday())
    week_labels = []
    week_values = []
    total_habits = max(len(habits), 1)

    for i in range(7):
        d = start_of_week + datetime.timedelta(days=i)
        d_iso = d.isoformat()
        week_labels.append(d.strftime("%a %d"))
        done_count = sum(1 for h in habits if d_iso in h.get("completed_dates", []))
        pct = round((done_count / total_habits) * 100) if habits else 0
        week_values.append(pct)

    month_labels = []
    month_values = []
    month_total_checks = 0
    month_possible_checks = len(habits) * num_days

    for day in range(1, num_days + 1):
        d_iso = f"{year:04d}-{month:02d}-{day:02d}"
        month_labels.append(str(day))
        done_count = sum(1 for h in habits if d_iso in h.get("completed_dates", []))
        month_total_checks += done_count
        pct = round((done_count / total_habits) * 100) if habits else 0
        month_values.append(pct)

    monthly_avg = (
        round((month_total_checks / month_possible_checks) * 100)
        if month_possible_checks > 0
        else 0
    )
    weekly_avg = round(sum(week_values) / 7) if week_values else 0

    return {
        "weekly_avg": weekly_avg,
        "monthly_avg": monthly_avg,
        "week_labels": week_labels,
        "week_values": week_values,
        "month_labels": month_labels,
        "month_values": month_values,
    }


def compute_todo_stats(todos_dict):
    result = {}
    for scope in ("daily", "weekly", "monthly"):
        items = todos_dict.get(scope, [])
        total = len(items)
        done = sum(1 for item in items if item.get("done"))
        pct = round((done / total) * 100) if total > 0 else 0
        result[scope] = {
            "total": total,
            "done": done,
            "pending": total - done,
            "pct": pct,
        }
    all_total = sum(result[s]["total"] for s in ("daily", "weekly", "monthly"))
    all_done = sum(result[s]["done"] for s in ("daily", "weekly", "monthly"))
    result["overall_pct"] = round((all_done / all_total) * 100) if all_total > 0 else 0
    result["overall_done"] = all_done
    result["overall_pending"] = all_total - all_done
    result["overall_total"] = all_total
    return result


@app.route("/")
def index():
    return redirect(url_for("tracker"))


@app.route("/tracker")
def tracker():
    data = load_data()
    auto_today = today_str()
    ym = request.args.get("month", current_ym())
    try:
        datetime.datetime.strptime(ym, "%Y-%m")
    except ValueError:
        ym = current_ym()

    selected_date = request.args.get("date", auto_today)
    if not selected_date.startswith(ym):
        selected_date = auto_today if auto_today.startswith(ym) else f"{ym}-01"

    enriched_habits = []
    for h in data["habits"]:
        item = dict(h)
        item["streak"] = calc_streak(h.get("completed_dates", []), selected_date)
        enriched_habits.append(item)

    stats = compute_habit_stats(data["habits"], ym, selected_date)
    return render_template(
        "tracker.html",
        page_title="HABIT TRACKER",
        active_page="tracker",
        auto_today=auto_today,
        current_month=ym,
        selected_date=selected_date,
        habits=enriched_habits,
        stats=stats,
        focus_summary=get_focus_summary(data),
    )


@app.route("/todos")
def todos():
    data = load_data()
    auto_today = today_str()
    todo_stats = compute_todo_stats(data["todos"])
    return render_template(
        "todos.html",
        page_title="HABIT TRACKER — TO DO LIST",
        active_page="todos",
        auto_today=auto_today,
        week_key=current_week_key(auto_today),
        month_key=current_ym(),
        todos=data["todos"],
        todo_stats=todo_stats,
        focus_summary=get_focus_summary(data),
    )


@app.route("/timetables")
def timetables():
    data = load_data()
    return render_template(
        "timetables.html",
        page_title="HABIT TRACKER — TIME TABLE",
        active_page="timetables",
        auto_today=today_str(),
        timetables=data.get("timetables", []),
        focus_summary=get_focus_summary(data),
    )


@app.route("/api/focus/log", methods=["POST"])
def api_focus_log():
    body = request.get_json(silent=True) or {}
    seconds = int(body.get("seconds") or 0)
    tag = (body.get("tag") or "Study").strip() or "Study"
    session_label = (body.get("session_label") or "Night Study").strip() or "Night Study"

    if seconds < 1 or seconds > 86400:
        return jsonify({"ok": False, "error": "Invalid duration"}), 400

    data = load_data()
    focus = data.setdefault("focus", {})
    focus["active_tag"] = tag
    focus["session_label"] = session_label

    add_focus_seconds(data, seconds)
    logs = focus.setdefault("logs", [])
    logs.append({
        "id": f"fl_{int(datetime.datetime.now().timestamp() * 1000)}",
        "tag": tag,
        "label": session_label,
        "seconds": seconds,
        "created_at": now_time_str(),
    })
    focus["logs"] = logs[-50:]
    save_data(data)
    return jsonify({"ok": True, "focus_summary": get_focus_summary(data)})


@app.route("/api/focus/tag/add", methods=["POST"])
def api_focus_add_tag():
    body = request.get_json(silent=True) or {}
    name = (body.get("name") or "").strip()
    color = (body.get("color") or "#22d3ee").strip() or "#22d3ee"
    if not name:
        return jsonify({"ok": False, "error": "Tag name required"}), 400

    data = load_data()
    focus = data.setdefault("focus", {})
    tags = focus.setdefault("tags", [])
    if not any(t.get("name", "").lower() == name.lower() for t in tags):
        tags.append({"name": name, "color": color})
    focus["active_tag"] = name
    save_data(data)
    return jsonify({"ok": True, "tags": tags, "active_tag": name})


@app.route("/api/habit/add", methods=["POST"])
def api_add_habit():
    body = request.get_json(silent=True) or {}
    name = (body.get("name") or "").strip()
    emoji = (body.get("emoji") or "🔥").strip() or "🔥"
    if not name:
        return jsonify({"ok": False, "error": "Habit name required"}), 400

    data = load_data()
    new_habit = {
        "id": f"h_{int(datetime.datetime.now().timestamp() * 1000)}",
        "name": name,
        "emoji": emoji,
        "completed_dates": [],
    }
    data["habits"].append(new_habit)
    save_data(data)
    return jsonify({"ok": True, "habit": new_habit})


@app.route("/api/habit/toggle", methods=["POST"])
def api_toggle_habit():
    body = request.get_json(silent=True) or {}
    habit_id = body.get("id")
    date_str = body.get("date") or today_str()

    data = load_data()
    for h in data["habits"]:
        if h["id"] == habit_id:
            dates = h.setdefault("completed_dates", [])
            if date_str in dates:
                dates.remove(date_str)
                done = False
            else:
                dates.append(date_str)
                done = True
            save_data(data)
            return jsonify({"ok": True, "done": done})

    return jsonify({"ok": False, "error": "Habit not found"}), 404


@app.route("/api/habit/delete", methods=["POST"])
def api_delete_habit():
    body = request.get_json(silent=True) or {}
    habit_id = body.get("id")

    data = load_data()
    before = len(data["habits"])
    data["habits"] = [h for h in data["habits"] if h["id"] != habit_id]
    if len(data["habits"]) == before:
        return jsonify({"ok": False, "error": "Habit not found"}), 404

    save_data(data)
    return jsonify({"ok": True})


@app.route("/api/todo/add", methods=["POST"])
def api_add_todo():
    body = request.get_json(silent=True) or {}
    scope = (body.get("scope") or "daily").strip().lower()
    text = (body.get("text") or "").strip()
    emoji = (body.get("emoji") or "✅").strip() or "✅"
    priority = (body.get("priority") or "Medium").strip()
    if priority not in ("High", "Medium", "Low"):
        priority = "Medium"
    if scope not in ("daily", "weekly", "monthly"):
        return jsonify({"ok": False, "error": "Invalid scope"}), 400
    if not text:
        return jsonify({"ok": False, "error": "Task text required"}), 400

    t_str = today_str()
    period_key = (
        t_str if scope == "daily"
        else current_week_key(t_str) if scope == "weekly"
        else current_ym()
    )

    data = load_data()
    item = {
        "id": f"t_{scope}_{int(datetime.datetime.now().timestamp() * 1000)}",
        "text": text,
        "emoji": emoji,
        "priority": priority,
        "done": False,
        "period_key": period_key,
    }
    data["todos"][scope].append(item)
    save_data(data)
    return jsonify({"ok": True, "item": item})


@app.route("/api/todo/toggle", methods=["POST"])
def api_toggle_todo():
    body = request.get_json(silent=True) or {}
    scope = (body.get("scope") or "").strip().lower()
    todo_id = body.get("id")
    if scope not in ("daily", "weekly", "monthly"):
        return jsonify({"ok": False, "error": "Invalid scope"}), 400

    data = load_data()
    for item in data["todos"][scope]:
        if item["id"] == todo_id:
            item["done"] = not bool(item.get("done"))
            save_data(data)
            return jsonify({"ok": True, "done": item["done"]})

    return jsonify({"ok": False, "error": "Todo not found"}), 404


@app.route("/api/todo/delete", methods=["POST"])
def api_delete_todo():
    body = request.get_json(silent=True) or {}
    scope = (body.get("scope") or "").strip().lower()
    todo_id = body.get("id")
    if scope not in ("daily", "weekly", "monthly"):
        return jsonify({"ok": False, "error": "Invalid scope"}), 400

    data = load_data()
    before = len(data["todos"][scope])
    data["todos"][scope] = [x for x in data["todos"][scope] if x["id"] != todo_id]
    if len(data["todos"][scope]) == before:
        return jsonify({"ok": False, "error": "Todo not found"}), 404

    save_data(data)
    return jsonify({"ok": True})


@app.route("/api/todo/clear-done", methods=["POST"])
def api_clear_done_todos():
    body = request.get_json(silent=True) or {}
    scope = (body.get("scope") or "").strip().lower()
    if scope not in ("daily", "weekly", "monthly"):
        return jsonify({"ok": False, "error": "Invalid scope"}), 400

    data = load_data()
    data["todos"][scope] = [x for x in data["todos"][scope] if not x.get("done")]
    save_data(data)
    return jsonify({"ok": True})


@app.route("/api/timetable/add", methods=["POST"])
def api_add_timetable():
    body = request.get_json(silent=True) or {}
    title = (body.get("title") or "").strip() or "Custom Timetable"
    data = load_data()
    tt = {
        "id": f"tt_{int(datetime.datetime.now().timestamp() * 1000)}",
        "title": title,
        "slots": [],
    }
    data["timetables"].append(tt)
    save_data(data)
    return jsonify({"ok": True, "timetable": tt})


@app.route("/api/timetable/delete", methods=["POST"])
def api_delete_timetable():
    body = request.get_json(silent=True) or {}
    tt_id = body.get("id")
    data = load_data()
    data["timetables"] = [t for t in data["timetables"] if t["id"] != tt_id]
    save_data(data)
    return jsonify({"ok": True})


@app.route("/api/timetable/slot/add", methods=["POST"])
def api_add_slot():
    body = request.get_json(silent=True) or {}
    tt_id = body.get("timetable_id")
    time_val = (body.get("time") or "").strip()
    subject = (body.get("subject") or "").strip()
    note = (body.get("note") or "").strip()

    if not time_val or not subject:
        return jsonify({"ok": False, "error": "Time and subject are required"}), 400

    data = load_data()
    for t in data["timetables"]:
        if t["id"] == tt_id:
            slot = {
                "id": f"s_{int(datetime.datetime.now().timestamp() * 1000)}",
                "time": time_val,
                "subject": subject,
                "note": note,
            }
            t["slots"].append(slot)
            save_data(data)
            return jsonify({"ok": True, "slot": slot})

    return jsonify({"ok": False, "error": "Timetable not found"}), 404


@app.route("/api/timetable/slot/delete", methods=["POST"])
def api_delete_slot():
    body = request.get_json(silent=True) or {}
    tt_id = body.get("timetable_id")
    slot_id = body.get("slot_id")

    data = load_data()
    for t in data["timetables"]:
        if t["id"] == tt_id:
            t["slots"] = [s for s in t["slots"] if s["id"] != slot_id]
            save_data(data)
            return jsonify({"ok": True})

    return jsonify({"ok": False, "error": "Slot not found"}), 404


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)

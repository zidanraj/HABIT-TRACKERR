import calendar
import datetime
import json
import os
from flask import Flask, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)
app.secret_key = "habit_tracker_3d_panel_secret"

DATA_FILE = "habit_data.json"


def today_str():
    return datetime.date.today().isoformat()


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
    }


def load_data():
    if not os.path.exists(DATA_FILE):
        data = default_data()
        save_data(data)
        return data
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if "habits" not in data or not isinstance(data["habits"], list):
            data["habits"] = []
        if "todos" not in data or not isinstance(data["todos"], dict):
            data["todos"] = {"daily": [], "weekly": [], "monthly": []}
        for k in ("daily", "weekly", "monthly"):
            if k not in data["todos"] or not isinstance(data["todos"][k], list):
                data["todos"][k] = []
            for item in data["todos"][k]:
                if "priority" not in item:
                    item["priority"] = "Medium"
        if "timetables" not in data or not isinstance(data["timetables"], list):
            data["timetables"] = []
        return data
    except Exception:
        data = default_data()
        save_data(data)
        return data


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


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
    )


@app.route("/timetables")
def timetables():
    data = load_data()
    return render_template(
        "timetables.html",
        page_title="HABIT TRACKER — TIME TABLE",
        active_page="timetables",
        auto_today=today_str(),
        timetables=data["timetables"],
    )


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

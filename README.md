# ✦ HABIT TRACKER

A mobile-friendly, multi-page **3D Habit Tracker, To-Do List & Time Table Web Panel** built with **Python (Flask)**, **Three.js**, and **Chart.js**, ready to deploy from GitHub to Render.

## ✨ Pages & Features

- **Tracker (`/tracker`):**
  - Auto-selected today's date (`YYYY-MM-DD`) + month (`YYYY-MM`) and custom date picker.
  - Add/remove habits with custom typed emojis or quick emoji presets.
  - Weekly and monthly habit completion percentages with interactive charts.
- **To Do List (`/todos`):**
  - Separate **Daily**, **Weekly**, and **Monthly** to-do lists with emojis, check/uncheck toggles, and delete buttons.
  - Live stats cards & progress bars for Daily, Weekly, Monthly, and Overall completion.
- **Time Table (`/timetables`):**
  - Create and delete multiple custom timetables with your own titles.
  - Add or remove time slots with custom **Time**, **Subject**, and **Note**.

## 📁 Project Structure

```text
HABIT-TRACKER/
├── app.py
├── requirements.txt
├── Procfile
├── README.md
├── habit_data.json
└── templates/
    ├── base.html
    ├── tracker.html
    ├── todos.html
    └── timetables.html

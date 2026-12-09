# ✦ HABIT TRACKER

> **3D Multi-Page Habit Tracker, Daily/Weekly/Monthly To-Do Studio & Multi-Timetable Web Panel**  
> Built with **Python (Flask)**, **Three.js**, and **Chart.js** — mobile-first, responsive, and ready for **GitHub + Render** deployment.

---

## 🔥 Overview

**HABIT TRACKER** is an all-in-one personal productivity web panel designed to run smoothly on both smartphones and desktops. It brings together **habit consistency tracking**, **scoped to-do lists with live analytics**, and **customizable multi-timetables** under a unified dark 3D glassmorphic interface.

---

## ✨ Core Features & Pages

### 1. Habit Tracker (`/tracker`)
- **Auto Date & Month Switching:** Automatically locks onto today's date (`YYYY-MM-DD`) while letting you switch months (`YYYY-MM`) or jump to any specific date.
- **Custom Habits + Emojis:** Add habits with any custom-typed emoji or quick-pick preset, mark completion per date, track live day streaks (`🔥 Xd`), and remove habits anytime.
- **Weekly & Monthly Analytics:** Real-time completion percentages paired with interactive **Chart.js** weekly bar and monthly line graphs.

### 2. To-Do List (`/todos`)
- **Three Dedicated Scopes:** Separate **Daily**, **Weekly**, and **Monthly** task lists with priority badges (`High`, `Medium`, `Low`) and custom emojis.
- **Live Stats & Comparison Chart:** Completion percentages, done/pending/total counts, progress bars, and a scope comparison chart.
- **Fast Filtering & Cleanup:** Filter tasks by `All`, `Pending`, or `Completed`, search keywords live, and clear finished items with `Clear Done`.

### 3. Time Table (`/timetables`)
- **Multiple Custom Timetables:** Create as many custom timetables as you want with your own titles (e.g., *Daily Routine*, *Exam Week*, *Workout Split*).
- **Full Slot Control:** Add or remove time blocks with custom **Time**, **Subject**, and **Note**, or delete entire timetables when no longer needed.

### 4. 3D UI & Mobile-First Experience
- **Three.js Background & Tilt Cards:** Wireframe 3D geometry in the background with smooth glass cards and subtle pointer tilt on wider screens.
- **Thumb-Friendly Mobile Layout:** Sticky top navigation bar paired with a bottom navigation dock (`📊 Tracker`, `✅ To Do`, `🗓️ Table`) on mobile viewports.

---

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

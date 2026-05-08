"""
app.py  — Flask web server for Hospital Robot Simulation
Run:   python app.py
Open:  http://localhost:5000
"""

import os
import time
from flask import Flask, render_template, request, jsonify, send_file
from sim_engine import sim
from nlp_parser import parse
from task import Task, Priority

app = Flask(__name__)

# ── Start simulation engine on launch ────────────────────────────────────────
sim.start()


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/3d")
def view3d():
    return render_template("view3d.html")

@app.route("/babylon")
def viewbjs():
    return render_template("viewbjs.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

@app.route("/advanced_dashboard")
def advanced_dashboard():
    return render_template("advanced_dashboard.html")

@app.route("/api/state")
def api_state():
    """Called every 100ms by the browser to get live simulation state."""
    return jsonify(sim.get_state())


@app.route("/api/task", methods=["POST"])
def api_task():
    """Submit a task via NLP text."""
    data = request.get_json()
    text = (data or {}).get("text", "").strip()

    if not text:
        return jsonify({"ok": False, "msg": "Empty input."})

    # Download command via text
    if any(kw in text.lower() for kw in ["download log", "save log", "export log"]):
        return api_download()

    task, msg = parse(text)
    if task:
        sim.add_task(task, source="nlp")
        return jsonify({"ok": True,  "msg": msg})
    else:
        return jsonify({"ok": False, "msg": msg})


@app.route("/api/pause", methods=["POST"])
def api_pause():
    sim.toggle_pause()
    return jsonify({"ok": True, "paused": sim.paused})


@app.route("/api/download")
def api_download():
    """Export CSV log and send it to the browser as a download."""
    path = sim.export_csv()
    return send_file(path, as_attachment=True,
                     download_name=os.path.basename(path),
                     mimetype="text/csv")


# ── Analytics API ─────────────────────────────────────────────

@app.route("/api/metrics")
def api_metrics():
    state = sim.get_state()

    total = state.get("total", 0)
    completed = state.get("completed", 0)
    pending = len(state.get("pending", []))
    robots = state.get("robots", [])

    active = sum(1 for r in robots if r["status"] != "idle")
    idle = len(robots) - active

    efficiency = (completed / total * 100) if total > 0 else 0

    return jsonify({
        "total": total,
        "completed": completed,
        "pending": pending,
        "active_robots": active,
        "idle_robots": idle,
        "efficiency": round(efficiency, 2)
    })
    import time

# store history
if not hasattr(sim, "history"):
    sim.history = []

@app.route("/api/advanced_metrics")
def advanced_metrics():
    state = sim.get_state()

    timestamp = time.time()

    entry = {
        "time": timestamp,
        "completed": state.get("completed", 0),
        "total": state.get("total", 0)
    }

    sim.history.append(entry)
    sim.history = sim.history[-50:]  # keep last 50 points

    robots = state.get("robots", [])

    robot_stats = []
    for r in robots:
        robot_stats.append({
            "name": r["name"],
            "status": r["status"]
        })

    return jsonify({
        "history": sim.history,
        "robots": robot_stats,
        "log": state.get("log", [])[-10:]
    })

if __name__ == "__main__":
    print("\n  Hospital Robot Simulation")
    print("  Open http://localhost:5000 in your browser\n")
    app.run(debug=False, port=5000, threaded=True)

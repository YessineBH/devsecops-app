"""Simple task list API used to demonstrate a DevSecOps pipeline."""

from flask import Flask, jsonify, request
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)

# Exposes /metrics for Prometheus (same role as Spring Actuator in TP4)
metrics = PrometheusMetrics(app)
metrics.info("app_info", "Application info", version="1.0.0")

# In-memory storage: enough for a demo, no database needed
tasks = {}
next_id = 1


@app.get("/")
def home():
    return jsonify(message="Hello from the DevSecOps demo app!")


@app.get("/health")
def health():
    return jsonify(status="UP")


@app.get("/tasks")
def list_tasks():
    return jsonify(list(tasks.values()))


@app.post("/tasks")
def create_task():
    global next_id
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    if not title:
        return jsonify(error="title is required"), 400

    task = {"id": next_id, "title": title, "done": False}
    tasks[next_id] = task
    next_id += 1
    return jsonify(task), 201


@app.get("/tasks/<int:task_id>")
def get_task(task_id):
    task = tasks.get(task_id)
    if task is None:
        return jsonify(error="task not found"), 404
    return jsonify(task)


@app.put("/tasks/<int:task_id>/done")
def complete_task(task_id):
    task = tasks.get(task_id)
    if task is None:
        return jsonify(error="task not found"), 404
    task["done"] = True
    return jsonify(task)


@app.delete("/tasks/<int:task_id>")
def delete_task(task_id):
    if tasks.pop(task_id, None) is None:
        return jsonify(error="task not found"), 404
    return "", 204

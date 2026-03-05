from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, request, send_file


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
DATA_FILE = DATA_DIR / "departments.json"
HTML_FILE = ROOT / "kmct-nexus-v2.html"
SECTIONS = {"timetable", "exams", "syllabus", "notes", "contact", "announce"}


def _base_dept() -> dict[str, list[dict[str, Any]]]:
    return {
        "timetable": [
            {"id": 1, "time": "09:00 AM", "subject": "Data Structures & Algorithms", "type": "lec", "room": "CSE Block - Room 101"},
            {"id": 2, "time": "10:00 AM", "subject": "Operating Systems", "type": "lec", "room": "CSE Block - Room 101"},
            {"id": 3, "time": "11:00 AM", "subject": "Break", "type": "break", "room": "-"},
            {"id": 4, "time": "12:00 PM", "subject": "Computer Networks", "type": "lec", "room": "CSE Block - Room 102"},
            {"id": 5, "time": "02:00 PM", "subject": "Programming Lab", "type": "lab", "room": "CSE Lab - L101"},
            {"id": 6, "time": "04:00 PM", "subject": "DBMS Lab", "type": "lab", "room": "CSE Lab - L102"},
        ],
        "exams": [
            {"id": 1, "date": "Apr 10", "subject": "Data Structures & Algorithms", "room": "Exam Hall A", "time": "10:00 AM"},
            {"id": 2, "date": "Apr 12", "subject": "Operating Systems", "room": "Exam Hall A", "time": "10:00 AM"},
            {"id": 3, "date": "Apr 14", "subject": "Computer Networks", "room": "Exam Hall B", "time": "10:00 AM"},
            {"id": 4, "date": "Apr 16", "subject": "Database Management Systems", "room": "Exam Hall A", "time": "10:00 AM"},
        ],
        "syllabus": [
            {"id": 1, "module": "Module 1", "subject": "Data Structures", "title": "Arrays, Linked Lists, Stacks, Queues"},
            {"id": 2, "module": "Module 2", "subject": "Data Structures", "title": "Trees: BST, AVL, Heaps & Graphs"},
            {"id": 3, "module": "Module 3", "subject": "Operating Systems", "title": "Process Management, Scheduling, Memory"},
            {"id": 4, "module": "Module 4", "subject": "Computer Networks", "title": "OSI/TCP-IP, Protocols, Routing"},
            {"id": 5, "module": "Module 5", "subject": "DBMS", "title": "ER Model, SQL, Normalization, Transactions"},
        ],
        "notes": [
            {"id": 1, "title": "Data Structures - Complete Notes (KTU S3)", "subject": "Data Structures", "type": "PDF"},
            {"id": 2, "title": "OS - Module 1-3 Notes", "subject": "Operating Systems", "type": "PDF"},
            {"id": 3, "title": "Computer Networks - Unit Notes", "subject": "Computer Networks", "type": "PDF"},
            {"id": 4, "title": "DBMS - SQL & Normalization Guide", "subject": "DBMS", "type": "PDF"},
        ],
        "contact": [
            {"id": 1, "name": "KMCT COE - CSE Dept", "role": "Department Office", "phone": "+91 90485 66888", "email": "cse@kmctcoe.ac.in"},
            {"id": 2, "name": "College Main Office", "role": "General Enquiry", "phone": "+91 90485 66888", "email": "coe@kmct.edu.in"},
        ],
        "announce": [
            {"id": 1, "title": "First Semester classes commence August 13, 2025", "type": "notice", "date": "Mar 05, 2026"},
            {"id": 2, "title": "Induction Programme: August 13-20, 2025", "type": "notice", "date": "Mar 05, 2026"},
            {"id": 3, "title": "KTU S5 exam timetable released - check portal", "type": "exam", "date": "Mar 03, 2026"},
        ],
    }


def _default_store() -> dict[str, dict[str, list[dict[str, Any]]]]:
    depts = ["CSE", "IT", "ECE", "EEE", "ME", "CE", "AU", "ASH", "MBA", "MCA"]
    base = _base_dept()
    return {d: copy.deepcopy(base) for d in depts}


def _ensure_data_file() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not DATA_FILE.exists():
        DATA_FILE.write_text(json.dumps(_default_store(), indent=2), encoding="utf-8")


def load_store() -> dict[str, dict[str, list[dict[str, Any]]]]:
    _ensure_data_file()
    raw = DATA_FILE.read_text(encoding="utf-8")
    return json.loads(raw)


def save_store(store: dict[str, dict[str, list[dict[str, Any]]]]) -> None:
    DATA_FILE.write_text(json.dumps(store, indent=2), encoding="utf-8")


def ensure_department(store: dict[str, Any], dept: str) -> None:
    if dept not in store:
        store[dept] = copy.deepcopy(_base_dept())


def next_id(items: list[dict[str, Any]]) -> int:
    if not items:
        return 1
    return max(int(x.get("id", 0)) for x in items) + 1


app = Flask(__name__)


@app.get("/")
def index():
    return send_file(HTML_FILE)


@app.get("/health")
def health():
    return jsonify({"ok": True})


@app.get("/api/departments")
def get_departments():
    store = load_store()
    return jsonify({"ok": True, "data": store})


@app.get("/api/departments/<dept>/data")
def get_department_data(dept: str):
    dept = dept.upper()
    store = load_store()
    ensure_department(store, dept)
    save_store(store)
    return jsonify({"ok": True, "dept": dept, "data": store[dept]})


@app.post("/api/departments/<dept>/<section>")
def add_entry(dept: str, section: str):
    dept = dept.upper()
    if section not in SECTIONS:
        return jsonify({"ok": False, "error": f"Invalid section: {section}"}), 400
    payload = request.get_json(silent=True) or {}
    store = load_store()
    ensure_department(store, dept)
    item = copy.deepcopy(payload)
    item["id"] = next_id(store[dept][section])
    store[dept][section].append(item)
    save_store(store)
    return jsonify({"ok": True, "dept": dept, "section": section, "item": item, "data": store[dept]})


@app.put("/api/departments/<dept>/<section>/<int:item_id>")
def update_entry(dept: str, section: str, item_id: int):
    dept = dept.upper()
    if section not in SECTIONS:
        return jsonify({"ok": False, "error": f"Invalid section: {section}"}), 400
    payload = request.get_json(silent=True) or {}
    store = load_store()
    ensure_department(store, dept)
    items = store[dept][section]
    idx = next((i for i, row in enumerate(items) if int(row.get("id", 0)) == item_id), -1)
    if idx < 0:
        return jsonify({"ok": False, "error": "Item not found"}), 404
    updated = copy.deepcopy(payload)
    updated["id"] = item_id
    items[idx] = updated
    save_store(store)
    return jsonify({"ok": True, "dept": dept, "section": section, "item": updated, "data": store[dept]})


@app.delete("/api/departments/<dept>/<section>/<int:item_id>")
def delete_entry(dept: str, section: str, item_id: int):
    dept = dept.upper()
    if section not in SECTIONS:
        return jsonify({"ok": False, "error": f"Invalid section: {section}"}), 400
    store = load_store()
    ensure_department(store, dept)
    before = len(store[dept][section])
    store[dept][section] = [x for x in store[dept][section] if int(x.get("id", 0)) != item_id]
    if len(store[dept][section]) == before:
        return jsonify({"ok": False, "error": "Item not found"}), 404
    save_store(store)
    return jsonify({"ok": True, "dept": dept, "section": section, "data": store[dept]})


if __name__ == "__main__":
    _ensure_data_file()
    app.run(host="127.0.0.1", port=5000, debug=True)

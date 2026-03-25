from flask import Flask, render_template, request, jsonify
import json
import os
import numpy as np

app = Flask(__name__)

DATA_FILE = os.path.join(os.path.dirname(__file__), "students_data.json")
PASS_MARK = 50
SUBJECTS = ["Mathematics", "Physics", "Chemistry", "English", "Biology"]
DEFAULT_EXAMS = ["Unit 1", "Unit 2", "Unit 3", "Mid-Term", "Unit 4"]

CLASS_AVERAGES = {
    "Mathematics": [68, 66, 64, 67, 63],
    "Physics":     [72, 70, 68, 71, 66],
    "Chemistry":   [75, 73, 72, 74, 71],
    "English":     [82, 80, 83, 81, 84],
    "Biology":     [70, 68, 67, 69, 66],
}


def load_students():
    """Load students from JSON file"""
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    # Return default students if no file exists
    return {
        "S001": {
            "name": "Arun Kumar",
            "grade": "10",
            "scores": {
                "Mathematics": [72, 65, 58, 61, 54],
                "Physics":     [80, 75, 70, 68, 65],
                "Chemistry":   [88, 85, 82, 86, 84],
                "English":     [90, 88, 91, 87, 92],
                "Biology":     [76, 74, 72, 70, 68],
            },
            "exams": DEFAULT_EXAMS.copy(),
        },
        "S002": {
            "name": "Priya Sharma",
            "grade": "10",
            "scores": {
                "Mathematics": [85, 88, 90, 87, 92],
                "Physics":     [60, 55, 50, 58, 45],
                "Chemistry":   [70, 68, 65, 72, 67],
                "English":     [95, 93, 96, 94, 97],
                "Biology":     [82, 80, 78, 83, 81],
            },
            "exams": DEFAULT_EXAMS.copy(),
        },
        "S003": {
            "name": "Rahul Verma",
            "grade": "10",
            "scores": {
                "Mathematics": [45, 42, 38, 40, 35],
                "Physics":     [50, 48, 44, 46, 40],
                "Chemistry":   [55, 52, 50, 48, 45],
                "English":     [65, 62, 60, 63, 58],
                "Biology":     [48, 45, 42, 44, 40],
            },
            "exams": DEFAULT_EXAMS.copy(),
        },
    }


def save_students(students):
    """Save students to JSON file"""
    with open(DATA_FILE, "w") as f:
        json.dump(students, f, indent=2)


def generate_id(students):
    """Generate a new unique student ID"""
    existing_ids = [int(k.replace("S", "")) for k in students.keys() if k.startswith("S")]
    new_num = max(existing_ids) + 1 if existing_ids else 1
    return f"S{new_num:03d}"


def analyze_student(student_id):
    STUDENTS = load_students()
    student = STUDENTS[student_id]
    scores = student["scores"]
    exams = student["exams"]
    result = {}

    # Latest scores & averages
    latest = {s: scores[s][-1] for s in SUBJECTS}
    averages = {s: round(sum(scores[s]) / len(scores[s]), 1) for s in SUBJECTS}
    class_latest = {s: CLASS_AVERAGES[s][-1] for s in SUBJECTS}

    # Weak subject detection
    weak_subjects = []
    for s in SUBJECTS:
        avg = averages[s]
        trend = scores[s][-1] - scores[s][0]
        if avg < 60 or scores[s][-1] < PASS_MARK:
            weak_subjects.append({
                "subject": s,
                "average": avg,
                "latest": scores[s][-1],
                "trend": trend,
                "vs_class": round(scores[s][-1] - class_latest[s], 1),
            })

    # Consistency score
    consistency = {}
    for s in SUBJECTS:
        sd = float(np.std(scores[s]))
        consistency[s] = round(max(0, 100 - sd * 3), 1)

    # Next exam prediction (linear regression)
    predictions = {}
    for s in SUBJECTS:
        x = list(range(len(scores[s])))
        y = scores[s]
        n = len(x)
        m = (n * sum(xi * yi for xi, yi in zip(x, y)) - sum(x) * sum(y)) / \
            (n * sum(xi**2 for xi in x) - sum(x)**2)
        b = (sum(y) - m * sum(x)) / n
        next_score = round(m * n + b, 1)
        predictions[s] = min(100, max(0, next_score))

    # Risk of failing
    risk_subjects = []
    for s in SUBJECTS:
        pred = predictions[s]
        trend = scores[s][-1] - scores[s][-3] if len(scores[s]) >= 3 else 0
        if pred < PASS_MARK or trend < -10:
            risk = "HIGH" if pred < 40 or trend < -15 else "MEDIUM"
            risk_subjects.append({"subject": s, "predicted": pred, "trend": trend, "risk": risk})

    overall_risk = "HIGH" if len(risk_subjects) >= 3 else ("MEDIUM" if len(risk_subjects) >= 1 else "LOW")

    # Smart recommendations
    recommendations = []
    for s in SUBJECTS:
        avg = averages[s]
        cons = consistency[s]
        pred = predictions[s]
        trend = scores[s][-1] - scores[s][0]

        if avg < 50:
            recommendations.append({
                "subject": s,
                "priority": "URGENT",
                "icon": "🚨",
                "message": f"Critical attention needed in {s} — average is {avg}.",
                "action": f"Revise last 3 units in {s} and solve past papers daily.",
            })
        elif avg < 65 and cons < 60:
            recommendations.append({
                "subject": s,
                "priority": "HIGH",
                "icon": "⚠️",
                "message": f"Low consistency in {s} (consistency score: {cons}).",
                "action": f"Focus more on {s} — practice concept-wise problems.",
            })
        elif trend < -10:
            recommendations.append({
                "subject": s,
                "priority": "MEDIUM",
                "icon": "📉",
                "message": f"Declining trend detected in {s}.",
                "action": f"Review recent {s} topics and identify gaps.",
            })
        elif avg >= 85 and cons >= 80:
            recommendations.append({
                "subject": s,
                "priority": "GOOD",
                "icon": "⭐",
                "message": f"Excellent performance in {s}!",
                "action": f"Maintain current study habit and attempt advanced problems.",
            })

    # Chart data
    chart_data = {"exams": exams, "subjects": {}, "class_averages": {}}
    for s in SUBJECTS:
        chart_data["subjects"][s] = scores[s]
        chart_data["class_averages"][s] = CLASS_AVERAGES[s]

    result = {
        "student": {"id": student_id, "name": student["name"], "grade": student["grade"]},
        "latest_scores": latest,
        "averages": averages,
        "class_latest": class_latest,
        "weak_subjects": weak_subjects,
        "consistency": consistency,
        "predictions": predictions,
        "risk_subjects": risk_subjects,
        "overall_risk": overall_risk,
        "recommendations": recommendations,
        "chart_data": chart_data,
        "overall_average": round(sum(averages.values()) / len(averages), 1),
        "overall_predicted": round(sum(predictions.values()) / len(predictions), 1),
    }
    return result


# ─── Routes ──────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    students = load_students()
    students_list = [{"id": sid, "name": s["name"], "grade": s["grade"]} for sid, s in students.items()]
    return render_template("index.html", students=students_list)


@app.route("/api/analyze/<student_id>")
def analyze(student_id):
    students = load_students()
    if student_id not in students:
        return jsonify({"error": "Student not found"}), 404
    return jsonify(analyze_student(student_id))


@app.route("/api/students")
def get_students():
    students = load_students()
    return jsonify([{"id": sid, "name": s["name"], "grade": s["grade"]} for sid, s in students.items()])


@app.route("/api/students", methods=["POST"])
def add_student():
    """Add a new student"""
    data = request.get_json()
    students = load_students()
    
    # Validation
    if not data.get("name") or not data.get("grade"):
        return jsonify({"error": "Name and grade are required"}), 400
    
    if not data.get("scores"):
        return jsonify({"error": "Scores are required"}), 400
    
    # Validate subjects and scores
    for subj in SUBJECTS:
        if subj not in data["scores"]:
            return jsonify({"error": f"Missing scores for {subj}"}), 400
        if not isinstance(data["scores"][subj], list) or len(data["scores"][subj]) < 1:
            return jsonify({"error": f"Scores for {subj} must be a non-empty list"}), 400
    
    student_id = generate_id(students)
    
    # Initialize scores with at least one exam
    scores = {}
    for subj in SUBJECTS:
        subject_scores = data["scores"][subj]
        # Ensure all scores are between 0-100
        scores[subj] = [max(0, min(100, int(s))) for s in subject_scores[:10]]
    
    students[student_id] = {
        "name": data["name"].strip(),
        "grade": str(data["grade"]),
        "scores": scores,
        "exams": data.get("exams", DEFAULT_EXAMS.copy()),
    }
    
    save_students(students)
    return jsonify({"id": student_id, "message": "Student added successfully"}), 201


@app.route("/api/students/<student_id>", methods=["PUT"])
def update_student(student_id):
    """Update an existing student"""
    data = request.get_json()
    students = load_students()
    
    if student_id not in students:
        return jsonify({"error": "Student not found"}), 404
    
    # Update fields if provided
    if data.get("name"):
        students[student_id]["name"] = data["name"].strip()
    if data.get("grade"):
        students[student_id]["grade"] = str(data["grade"])
    
    if data.get("scores"):
        for subj in SUBJECTS:
            if subj in data["scores"]:
                subject_scores = data["scores"][subj]
                students[student_id]["scores"][subj] = [max(0, min(100, int(s))) for s in subject_scores[:10]]
    
    if data.get("exams"):
        students[student_id]["exams"] = data["exams"]
    
    save_students(students)
    return jsonify({"message": "Student updated successfully"})


@app.route("/api/students/<student_id>", methods=["DELETE"])
def delete_student(student_id):
    """Delete a student"""
    students = load_students()
    
    if student_id not in students:
        return jsonify({"error": "Student not found"}), 404
    
    student_name = students[student_id]["name"]
    del students[student_id]
    save_students(students)
    
    return jsonify({"message": f"Student '{student_name}' deleted successfully"})


@app.route("/api/students/<student_id>/scores", methods=["POST"])
def add_exam_score(student_id):
    """Add scores for a new exam"""
    data = request.get_json()
    students = load_students()
    
    if student_id not in students:
        return jsonify({"error": "Student not found"}), 404
    
    if not data.get("exam_name"):
        return jsonify({"error": "Exam name is required"}), 400
    
    # Add new exam name
    students[student_id]["exams"].append(data["exam_name"])
    
    # Add scores for each subject
    if data.get("scores"):
        for subj in SUBJECTS:
            if subj in data["scores"]:
                score = max(0, min(100, int(data["scores"][subj])))
                students[student_id]["scores"][subj].append(score)
    
    save_students(students)

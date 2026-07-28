# routes/dashboard.py
# Protected dashboard routes: home stats, new assessment, output, history.
# The triage agent is invoked here when a patient form is submitted.

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required
from sqlalchemy import or_

from database import db
from models import Patient
from services.triage_agent import run_triage_agent

# Blueprint for authenticated triage workflows
dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/dashboard")
@login_required
def home():
    """Dashboard with summary cards for patient counts by severity."""
    total = Patient.query.count()
    # Critical card = Critical + High; Moderate = Medium; Low = Low
    critical_only = Patient.query.filter_by(severity="Critical").count()
    high = Patient.query.filter_by(severity="High").count()
    moderate = Patient.query.filter_by(severity="Medium").count()
    low = Patient.query.filter_by(severity="Low").count()

    recent = Patient.query.order_by(Patient.created_at.desc()).limit(5).all()

    return render_template(
        "dashboard.html",
        total=total,
        critical_cases=critical_only + high,
        moderate_cases=moderate,
        low_cases=low,
        recent=recent,
    )


@dashboard_bp.route("/assessment", methods=["GET", "POST"])
@login_required
def assessment():
    """
    New Assessment page.
    GET  -> show patient form
    POST -> run agentic triage workflow and save to SQLite
    """
    if request.method == "POST":
        # Visible in the Flask terminal as soon as submit arrives
        print(">>> Assessment POST received — calling Ollama Cloud…")

        # Step 1 — Collect patient information from the form
        patient_data = {
            "patient_name": request.form.get("patient_name", "").strip(),
            "age": request.form.get("age", "").strip(),
            "gender": request.form.get("gender", "").strip(),
            "symptoms": request.form.get("symptoms", "").strip(),
            "duration": request.form.get("duration", "").strip() or "Not specified",
            "diseases": request.form.get("diseases", "").strip() or "None",
            "medications": request.form.get("medications", "").strip() or "None",
        }

        # Basic validation
        if not patient_data["patient_name"] or not patient_data["symptoms"]:
            flash("Patient name and symptoms are required.", "error")
            return render_template("assessment.html")

        try:
            age_value = int(patient_data["age"])
            if age_value < 0 or age_value > 120:
                raise ValueError("Age out of range")
        except ValueError:
            flash("Please enter a valid age (0–120).", "error")
            return render_template("assessment.html")

        # Steps 2–8 — Agentic AI: reason, classify, recommend, score
        ai_result = run_triage_agent(patient_data)

        # Step 9 — Store everything into SQLite
        record = Patient(
            patient_name=patient_data["patient_name"],
            age=age_value,
            gender=patient_data["gender"] or "Other",
            symptoms=patient_data["symptoms"],
            duration=patient_data["duration"],
            diseases=patient_data["diseases"],
            medications=patient_data["medications"],
            condition=ai_result["condition"],
            severity=ai_result["severity"],
            recommendation=ai_result["recommendation"],
            confidence=ai_result["confidence"],
            reasoning=ai_result["reasoning"],
        )
        db.session.add(record)
        db.session.commit()

        flash("Triage assessment completed and saved.", "success")
        return redirect(url_for("dashboard.output", patient_id=record.id))

    return render_template("assessment.html")


@dashboard_bp.route("/output/<int:patient_id>")
@login_required
def output(patient_id):
    """Display triage results for a single patient assessment."""
    patient = Patient.query.get_or_404(patient_id)
    return render_template("output.html", patient=patient)


@dashboard_bp.route("/history")
@login_required
def history():
    """History page with search across previous assessments."""
    query = request.args.get("q", "").strip()

    base = Patient.query
    if query:
        like = f"%{query}%"
        base = base.filter(
            or_(
                Patient.patient_name.ilike(like),
                Patient.condition.ilike(like),
                Patient.severity.ilike(like),
                Patient.symptoms.ilike(like),
            )
        )

    patients = base.order_by(Patient.created_at.desc()).all()
    return render_template("history.html", patients=patients, q=query)


@dashboard_bp.route("/delete/<int:patient_id>", methods=["POST"])
@login_required
def delete_patient(patient_id):
    """Delete an assessment record from history."""
    patient = Patient.query.get_or_404(patient_id)
    db.session.delete(patient)
    db.session.commit()
    flash(f"Assessment for {patient.patient_name} deleted.", "success")
    return redirect(url_for("dashboard.history"))


@dashboard_bp.route("/demo")
def demo():
    """
    Try Demo — redirects guests to login with a friendly message.
    (Demo assessments require an authenticated session.)
    """
    flash("Please register or log in to try the triage demo.", "success")
    return redirect(url_for("auth.register"))

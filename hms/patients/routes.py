"""Patient registration desk (blueprint ``patients``; split from Routes.py in #9).

Per-user working state lives in the session (finding F4, issue #10):
session['pid'] is the patient selected in the current workflow.
"""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from hms.auth.decorators import DESK, role_required
from hms.extensions import db
from hms.forms import Patient_create, Patient_delete, Patient_update, delete_result
from hms.models import Patient_details

bp = Blueprint("patients", __name__)


@bp.route("/CreatePatient", methods=['GET', 'POST'])
@role_required(DESK)
def create_patient():

    # If form has been submitted
    form = Patient_create()
    if request.method == 'POST':
        if form.validate_on_submit():
            ssn_id = form.ssn_id.data
            name = form.patient_name.data
            age = form.patient_age.data
            date = form.date.data
            bed_type = form.Type_of_bed.data
            address = form.address.data
            state = request.form.get('stt')
            city = request.form.get('state_list')
            # Add the patient to the database
            details = Patient_details(
                name, age, ssn_id, date, bed_type, address, city, state, status="Admitted")
            db.session.add(details)
            db.session.commit()
            flash("Patient creation initiated successfully", "success")
    return render_template("create_patient.html", title="Create Patient", form=form)


@bp.route("/DeletePatient", methods=["GET", "POST"])
@role_required(DESK)
def delete_patient():

    form = Patient_delete()
    if form.validate_on_submit():
        session['pid'] = int(form.patient_id.data)
        # Query for patient_details
        patient = Patient_details.query.filter(
            Patient_details.id == int(form.patient_id.data))
        for patient_1 in patient:
            if patient_1:
                form2 = delete_result()
                flash("patient found", "success")
                return render_template("delete_patient2.html", title="Delete patient", patient=patient, form=form2)
        flash("patient not found", "danger")
    return render_template("delete_patient.html", title="Delete Patient", form=form)


@bp.route("/deletepatient2", methods=["GET", "POST"])
@role_required(DESK)
def delete_patient2():

    form2 = delete_result()
    if form2.validate_on_submit():
        pid = session.get('pid')
        # delete query
        Patient_details.query.filter_by(id=pid).delete()
        db.session.commit()
        flash("patient deleted successfully", "success")

        return redirect(url_for('patients.delete_patient'))
    else:
        flash("patient delete failed . Please try again", "danger")
        return redirect(url_for('patients.delete_patient'))


@bp.route("/SearchPatient", methods=["GET", "POST"])
@role_required(DESK)
def search_patient():

    form = Patient_delete()
    if request.method == 'POST':
        if form.validate_on_submit():
            session['pid'] = int(form.patient_id.data)
            # Query for patient_details
            patient = Patient_details.query.filter(
                Patient_details.id == int(form.patient_id.data))
            for patient_1 in patient:
                if patient_1:
                    flash("patient found", "success")
                    return render_template("search_patient.html", title="Search patient", patient=patient, form=form)
            flash("patient not found", "danger")
    return render_template("search_patient.html", title="Search Patient", form=form)


@bp.route("/UpdatePatient", methods=["GET", "POST"])
@role_required(DESK)
def update_patient():
    flag = 0

    form = Patient_delete()
    if form.validate_on_submit():
        session['pid'] = int(form.patient_id.data)
        # Query for patient details
        patient = Patient_details.query.filter(
            Patient_details.id == int(form.patient_id.data))
        for patient_1 in patient:
            if patient_1:
                flash("patient found", "success")
                flag = 1
                # Display the update form
                form2 = Patient_update(Type_of_bed=patient_1.bed_type, date=patient_1.admission_date,
                                       address=patient_1.address, patient_name=patient_1.name, patient_age=patient_1.age)
                return render_template("update_patient.html", title="Update Patient", form=form, form2=form2, flag=flag, patient_s=patient)
        flash("Patient not found", "danger")
    return render_template("update_patient.html", title="Update Patient", form=form, flag=flag)


@bp.route("/UpdatePatient2", methods=["GET", "POST"])
@role_required(DESK)
def update_result():

    form = Patient_update()
    pid = session.get('pid')
    if request.method == "POST":
        if form.validate_on_submit():
            if request.form.get('stt') != "":
                if request.form.get('state_list') == None or request.form.get('state_list') == "":
                    # Query for patient Details
                    patient = Patient_details.query.filter(
                        Patient_details.id == pid)
                    for patient_1 in patient:
                        if patient_1:

                            flag = 1
                            flash(
                                "You have to select city if you change state", "danger")
                            form2 = Patient_update(Type_of_bed=patient_1.bed_type, date=patient_1.admission_date,
                                                   address=patient_1.address, patient_name=patient_1.name, patient_age=patient_1.age)
                            return render_template("update_patient.html", title="Update Patient", form=form, form2=form2, flag=flag, patient_s=patient)
            if request.form.get('stt') == "":
                name = form.patient_name.data
                age = form.patient_age.data
                date = form.date.data
                bed_type = form.Type_of_bed.data
                address = form.address.data
                # Update the patient_details table
                Patient_details.query.filter_by(id=pid).update({"name": name})
                Patient_details.query.filter_by(
                    id=pid).update({"admission_date": date})
                Patient_details.query.filter_by(id=pid).update({"age": age})
                Patient_details.query.filter_by(
                    id=pid).update({"bed_type": bed_type})
                Patient_details.query.filter_by(
                    id=pid).update({"address": address})
            else:
                name = form.patient_name.data
                age = form.patient_age.data
                date = form.date.data
                bed_type = form.Type_of_bed.data
                address = form.address.data
                city = request.form.get('state_list')
                state = request.form.get('stt')
                # Update the patient_details table
                Patient_details.query.filter_by(id=pid).update({"name": name})
                Patient_details.query.filter_by(
                    id=pid).update({"admission_date": date})
                Patient_details.query.filter_by(id=pid).update({"city": city})
                Patient_details.query.filter_by(
                    id=pid).update({"state": state})
                Patient_details.query.filter_by(id=pid).update({"age": age})
                Patient_details.query.filter_by(
                    id=pid).update({"bed_type": bed_type})
                Patient_details.query.filter_by(
                    id=pid).update({"address": address})
            # Commit the changes
            db.session.commit()
            flash("Patient update intiated successfully!", "success")
            return redirect(url_for('patients.update_patient'))
        # Query for patient_details
        patient = Patient_details.query.filter(Patient_details.id == pid)
        for patient_1 in patient:
            if patient_1:
                flag = 1
                flash("Please enter AGE in integer format and less than or equal to 3 digits in length!", "danger")
                form2 = Patient_update(Type_of_bed=patient_1.bed_type, date=patient_1.admission_date,
                                       address=patient_1.address, patient_name=patient_1.name, patient_age=patient_1.age)
                return render_template("update_patient.html", title="Update Patient", form=form, form2=form2, flag=flag, patient_s=patient)


@bp.route("/ViewAllPatients")
@role_required(DESK)
def view_patient():
    # Query for all admitted patients
    patient = Patient_details.query.filter_by(status="Admitted")
    return render_template("view_patients.html", patients=patient)

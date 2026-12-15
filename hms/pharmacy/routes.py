"""Pharmacy: find a patient, build a medicine cart, issue it (blueprint ``pharmacy``).

Split from Routes.py in #9. The cart lives in session['issue_med'] and the
selected patient in session['pid'] (finding F4, issue #10).
"""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from hms.auth.decorators import PHARMACY, role_required
from hms.extensions import db
from hms.forms import Patient_delete, issue_medicine_form
from hms.models import Medicine, Patient_details, Patient_Medicine
from hms.queries import patient_medicines

bp = Blueprint("pharmacy", __name__)


@bp.route("/GetPatientDetails/Medicine", methods=["GET", "POST"])
@role_required(PHARMACY)
def get_patient():

    form = Patient_delete()
    if request.method == 'POST':
        if form.validate_on_submit():
            session['pid'] = int(form.patient_id.data)
            # Query for patient details
            patient = Patient_details.query.filter(
                Patient_details.id == int(form.patient_id.data))
            for patient_1 in patient:
                if patient_1:
                    flash("Patient found!", "success")
                    session['issue_med'] = None
                    medicine = patient_medicines(patient_1)
                    if medicine != None:
                        return render_template("get_patient_details.html", title="Search patient", patient=patient, medicine=medicine.all())
                    else:
                        return render_template("get_patient_details.html", title="Search patient", patient=patient)
            flash("patient not found", "danger")
    return render_template("get_patient_details.html", title="Get Patient Details", form=form)


@bp.route("/IssueMedicine", methods=["GET", "POST"])
@role_required(PHARMACY)
def issue_medicine():
    issue_med = session.get('issue_med')
    form = issue_medicine_form()
    form.medicine_name.choices = []
    medicine = Medicine.query.all()
    for med in medicine:
        # Populate the medicine select form
        form.medicine_name.choices += [(med.medicine_name, med.medicine_name + ' || Qty: ' + str(med.medicine_quantity))]
    if form.validate_on_submit():
        name = form.medicine_name.data
        quantity = form.quantity.data
        # Query for medicines
        med = Medicine.query.filter(
            Medicine.medicine_name == form.medicine_name.data).first()
        medid = med.id
        rate = med.medicine_amount
        # Update issue_med dict
        if issue_med == None:
            issue_med = {}
            issue_med[name] = {
                'name': name, 'quantity': quantity, 'medid': medid, 'rate': rate}
        else:
            issue_med[name] = {
                'name': name, 'quantity': quantity, 'medid': medid, 'rate': rate}
        session['issue_med'] = issue_med
        flash("Medicine Added!", "success")
        return render_template("issue_medicine.html", form=form, medicine=issue_med)
    return render_template("issue_medicine.html", form=form, medicine=issue_med)


@bp.route("/medicine_update", methods=["POST"])  # changes data: POST only (#34)
@role_required(PHARMACY)
def update():
    issue_med = session.get('issue_med')
    pid = session.get('pid')
    # An empty cart or a missing patient used to crash with HTTP 500 (F18, issue #13).
    if not issue_med:
        flash("No medicines selected: add at least one before updating.", "danger")
        return redirect(url_for('pharmacy.get_patient'))
    if not pid:
        flash("No patient selected: search for the patient first.", "danger")
        return redirect(url_for('pharmacy.get_patient'))
    for i in issue_med:
        med_name = str(issue_med[i]['name'])
        med_id = int(issue_med[i]['medid'])
        med_quant = int(issue_med[i]['quantity'])
        # Query for Medicines
        medicine = Medicine.query.filter(
            Medicine.medicine_name == med_name).first()
        current_quant = medicine.medicine_quantity
        new_quant = current_quant-med_quant
        # Query for patient_medicines
        patient = Patient_Medicine.query.filter(
            Patient_Medicine.patient_id == pid, Patient_Medicine.medicine_id == med_id).first()
        if patient == None:
            # Query for Patient_Medicine 
            db.session.add(Patient_Medicine(
                patient_id=pid, medicine_quantity=med_quant, medicine_id=med_id))
            medicine.medicine_quantity = new_quant
            db.session.commit()
        else:
            # Update Medicine Quantity
            medicine.medicine_quantity = new_quant
            patient.medicine_quantity += med_quant
            db.session.commit()
    session['issue_med'] = None
    flash("successfully updated", "success")
    return redirect(url_for('pharmacy.get_patient'))

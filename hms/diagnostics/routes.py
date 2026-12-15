"""Diagnostics: find a patient, build a test cart, record it (blueprint ``diagnostics``).

Split from Routes.py in #9. The cart lives in session['add_test'] and the
selected patient in session['pid'] (finding F4, issue #10).
"""

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from hms.auth.decorators import DIAGNOSTICS, role_required
from hms.extensions import db
from hms.forms import Patient_delete, add_diagnosis
from hms.models import Diagnosis, Patient_details, Patient_test

bp = Blueprint("diagnostics", __name__)


@bp.route("/GetPatientDetails/Diagnostics", methods=["GET", "POST"])
@role_required(DIAGNOSTICS)
def patient_diagnosis():

    form = Patient_delete()
    if request.method == 'POST':
        if form.validate_on_submit():
            pid = int(form.patient_id.data)
            session['pid'] = pid
            patient = Patient_details.query.filter(Patient_details.id == int(form.patient_id.data))
            for patient_1 in patient:
                if patient_1:
                    session['add_test'] = None
                    flash("patient found", "success")
                    # Query for patient_diagnostics
                    if Patient_test.query.filter(Patient_test.patient_id == patient_1.id).first() == None:
                        return render_template(
                            "get_patient_diagnosis.html", title="Search patient", patient=patient, pid=pid
                        )
                    else:
                        x = Patient_test.query.join(Diagnosis, Patient_test.test_id == Diagnosis.id).filter(
                            Patient_test.patient_id == patient_1.id
                        )
                        return render_template(
                            "get_patient_diagnosis.html", title="Search patient", patient=patient, pid=pid, tests=x
                        )
            flash("patient not found", "danger")
    return render_template("get_patient_diagnosis.html", title="Get Patient Diagnostics", form=form)


@bp.route("/Diagnostics", methods=["GET", "POST"])
@role_required(DIAGNOSTICS)
def diagnostics():
    pid = session.get('pid')
    add_test = session.get('add_test')
    form = add_diagnosis()
    if form.validate_on_submit():
        testname = form.diagnosis.data
        # Query for Diagnostics
        test = Diagnosis.query.filter(Diagnosis.test_name == testname).first()
        if add_test == None:
            add_test = {}
            add_test[testname] = {'name': testname, 'amount': test.test_amount}
        else:
            add_test[testname] = {'name': testname, 'amount': test.test_amount}
        session['add_test'] = add_test
        flash("medicine added", "success")
        return render_template("diagnostics.html", pid=pid, title="Conduct Diagnostics", form=form, tests=add_test)
    return render_template("diagnostics.html", pid=pid, title="Conduct Diagnostics", form=form, tests=add_test)


@bp.route('/updatetest', methods=['POST'])  # changes data: POST only (#34)
@role_required(DIAGNOSTICS)
def update_test():
    pid = session.get('pid')
    add_test = session.get('add_test')
    # An empty cart or a missing patient used to crash with HTTP 500 (F18, issue #13).
    if not add_test:
        flash("No tests selected: add at least one before updating.", "danger")
        return redirect(url_for('diagnostics.patient_diagnosis'))
    if not pid:
        flash("No patient selected: search for the patient first.", "danger")
        return redirect(url_for('diagnostics.patient_diagnosis'))
    for i in add_test:
        name = add_test[i]['name']
        # Query for diagnostics
        test = Diagnosis.query.filter(Diagnosis.test_name == name).first()
        tid = test.id
        # Add the diagnostic to db
        db.session.add(Patient_test(patient_id=pid, test_id=tid))
        db.session.commit()
    session['add_test'] = None
    flash("Successfully updated", "success")
    return redirect(url_for('diagnostics.patient_diagnosis'))

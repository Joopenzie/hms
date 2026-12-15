"""Final bill and discharge (blueprint ``billing``; split from Routes.py in #9)."""
from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for

from hms.auth.decorators import DESK, role_required
from hms.extensions import db
from hms.forms import Patient_delete
from hms.models import Diagnosis, Patient_details, Patient_test
from hms.queries import patient_medicines

bp = Blueprint("billing", __name__)


@bp.route('/FinalBilling', methods=["GET", "POST"])
@role_required(DESK)
def billing():
    mbill = 0
    tbill = 0
    form = Patient_delete()
    if request.method == 'POST':
        mbill = 0
        tbill = 0
        if form.validate_on_submit():
            # Query for patient details
            patient = Patient_details.query.filter(
                Patient_details.id == int(form.patient_id.data))
            for patient_1 in patient:
                if patient_1:
                    flash("Patient found", "success")
                    mbill = 0
                    tbill = 0
                    medicine = patient_medicines(patient_1)
                    if medicine:
                        for m in medicine:
                            mbill = mbill + \
                                (m.medicine.medicine_amount*m.medicine_quantity)
                    # Query for patient diagnostics
                    test = Patient_test.query.join(Diagnosis, Patient_test.test_id == Diagnosis.id).filter(
                        Patient_test.patient_id == patient_1.id)
                    if test:
                        for t in test:
                            tbill = tbill+t.diagnosis.test_amount
                    # Calculate the number of days since the admission
                    days = date.today() - patient[0].admission_date
                    # Calculate the room charges
                    if patient[0].bed_type.lower() == 'general ward':
                        charges = 2000
                    elif patient[0].bed_type.lower() == 'semi sharing':
                        charges = 4000
                    elif patient[0].bed_type.lower() == 'single room':
                        charges = 8000
                    else:
                        # Unknown bed type: no rate to bill with (F18, issue #13).
                        flash("Unknown bed type '%s': room charges cannot be calculated." % patient[0].bed_type, "danger")
                        return render_template('billing.html', form=form, tbill=0, mbill=0, total=0)
                    return render_template('billing.html', patient=patient, medicine=medicine, tests=test, mbill=mbill, tbill=tbill, days=days, charges=charges, total=str(days * charges).replace("days, 0:00:00", ""), pid=patient[0].id)
            flash("Patient not found!", "danger")
    return render_template('billing.html', form=form, tbill=tbill, mbill=mbill, total=0)


@bp.route('/Discharge', methods=["POST"])
@role_required(DESK)
def discharge():
    patient = Patient_details.query.filter_by(
        id=request.form.get('pid')).first()
    if patient:
        # Check if the patient is already discharged
        if patient.status == 'Discharged':
            flash("Patient already Discharged!", "danger")
        else:
            # Discharge the patient
            patient.status = 'Discharged'
            db.session.commit()
            flash("Successfully Discharged the patient!", "success")
    return redirect(url_for('billing.billing'))

"""Final bill and discharge (blueprint ``billing``; split from Routes.py in #9)."""

from flask import Blueprint, flash, redirect, render_template, request, url_for

from hms.auth.decorators import DESK, role_required
from hms.billing.services import UnknownBedType, calculate_bill
from hms.extensions import db
from hms.forms import Patient_delete
from hms.models import Diagnosis, Patient_details, Patient_test
from hms.queries import patient_medicines

bp = Blueprint("billing", __name__)


@bp.route('/FinalBilling', methods=["GET", "POST"])
@role_required(DESK)
def billing():
    """HTTP only: find the patient, gather the lines, let services.calculate_bill price them (#14)."""
    form = Patient_delete()
    if request.method != 'POST' or not form.validate_on_submit():
        return render_template('billing.html', form=form, tbill=0, mbill=0, total=0)
    patient = Patient_details.query.filter(Patient_details.id == int(form.patient_id.data))
    found = patient.first()
    if found is None:
        flash("Patient not found!", "danger")
        return render_template('billing.html', form=form, tbill=0, mbill=0, total=0)
    flash("Patient found", "success")
    medicine = patient_medicines(found)
    test = Patient_test.query.join(Diagnosis, Patient_test.test_id == Diagnosis.id).filter(
        Patient_test.patient_id == found.id
    )
    try:
        bill = calculate_bill(
            found.admission_date,
            found.bed_type,
            medicines=[(m.medicine.medicine_amount, m.medicine_quantity) for m in (medicine or [])],
            tests=[t.diagnosis.test_amount for t in test],
        )
    except UnknownBedType:
        # Unknown bed type: no rate to bill with (F18, issue #13).
        flash("Unknown bed type '%s': room charges cannot be calculated." % found.bed_type, "danger")
        return render_template('billing.html', form=form, tbill=0, mbill=0, total=0)
    return render_template(
        'billing.html',
        patient=patient,
        medicine=medicine,
        tests=test,
        mbill=bill.medicines,
        tbill=bill.tests,
        days=bill.days,
        charges=bill.rate,
        total=bill.room,
        pid=found.id,
    )


@bp.route('/Discharge', methods=["POST"])
@role_required(DESK)
def discharge():
    patient = Patient_details.query.filter_by(id=request.form.get('pid')).first()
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

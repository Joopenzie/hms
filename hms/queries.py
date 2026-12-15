"""Read-only queries shared by several blueprints (issue #9)."""

from hms.models import Medicine, Patient_Medicine


def patient_medicines(patient):
    """Medicines issued to ``patient`` (joined with Medicine), or None if there are none.

    Shared by the pharmacy and billing blueprints; was Routes.med_patient."""
    mid = patient.id
    if Patient_Medicine.query.filter(Patient_Medicine.patient_id == mid).first() == None:
        return None
    else:
        x = Patient_Medicine.query.join(Medicine, Patient_Medicine.medicine_id == Medicine.id).filter(
            Patient_Medicine.patient_id == mid
        )
        return x

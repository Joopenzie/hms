"""Patient record changes used by the registration desk (extracted in #14).

The view in ``hms/patients/routes.py`` used to issue one UPDATE per column,
duplicated for the "state changed" and "state unchanged" branches.
"""

from hms.models import Patient_details


def update_patient(patient_id, name, age, admission_date, bed_type, address, city=None, state=None):
    """Update a patient's editable fields in one statement; the caller commits.

    ``city`` and ``state`` are written only when ``state`` is given (the desk
    changed the state). Returns the number of rows updated (0 or 1).
    """
    values = {
        "name": name,
        "admission_date": admission_date,
        "age": age,
        "bed_type": bed_type,
        "address": address,
    }
    if state is not None:
        values.update({"city": city, "state": state})
    return Patient_details.query.filter_by(id=patient_id).update(values)

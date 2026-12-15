"""Role-based access control (issue #12, finding F5).

The role is stored in ``user_store.role`` and copied into the session at login.
Before #12 it was derived from the last character of the login name, so any
user could get any role by choosing a login that ends in A, P or D.
"""

from functools import wraps

from flask import flash, redirect, session, url_for

DESK = "registration_desk_executive"
PHARMACY = "pharmacy_executive"
DIAGNOSTICS = "diagnostic_executive"
ROLES = (DESK, PHARMACY, DIAGNOSTICS)

# Only used to migrate databases created by the legacy version (flask upgrade-db).
LEGACY_SUFFIX_ROLE = {"A": DESK, "P": PHARMACY, "D": DIAGNOSTICS}

DENIED = "You are not authorised to access that! Please login with proper credentials."


def current_role():
    """Role of the logged-in user, or None."""
    if not session.get("user"):
        return None
    return session.get("role")


def role_required(*roles):
    """Allow the view only to the given roles (any logged-in role if none given)."""
    allowed = tuple(roles) or ROLES

    def decorator(view):
        @wraps(view)
        def guarded(*args, **kwargs):
            if current_role() not in allowed:
                flash(DENIED, "danger")
                return redirect(url_for("auth.main"))
            return view(*args, **kwargs)

        guarded.required_roles = allowed
        return guarded

    return decorator


login_required = role_required()

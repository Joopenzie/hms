"""Login, home page and logout (blueprint ``auth``; split from Routes.py in #9)."""

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from hms.auth.decorators import ROLES, current_role, login_required
from hms.forms import Login_form
from hms.models import UserStore

bp = Blueprint("auth", __name__)


def check_session():
    """Role of the logged-in user, or None. Since #12 the role comes from the
    database (user_store.role, stored in the session at login), not from the
    last character of the login name (finding F5)."""
    return current_role()


@bp.route("/", methods=["GET", "POST"])
@bp.route("/login", methods=["GET", "POST"])
def main():
    if check_session():
        return render_template('index.html', user=session['user'])
    form = Login_form()
    if request.method == 'POST':
        # Validate the form
        if form.validate_on_submit():
            # Check the credentials
            # Look the user up by login, then verify the hash (issue #11, F6).
            user = UserStore.query.filter_by(login=request.form.get('username')).first()
            if user is not None and user.check_password(request.form.get('password')):
                if user.role not in ROLES:
                    flash("This account has no role. Ask an administrator to assign one.", "danger")
                    return render_template('login.html', title="Login", form=form)
                flash("Login successful!", "success")
                session['user'] = request.form.get('username')
                session['role'] = user.role
                session['stakeholder'] = user.role  # shown by index.html
                return redirect(url_for('auth.main'))
            else:
                flash("Invalid credentials!", "danger")
                return render_template('login.html', title="Login", form=form)
    return render_template('login.html', title="Login", form=form)


@bp.route("/index")
@login_required
def index():
    return render_template("index.html")


@bp.route("/logout")
@login_required
def logout():
    if 'user' in session:
        session['user'] = None
        session.pop('role', None)
        flash("Successfully Logged Out!", "success")
    return redirect(url_for('auth.main'))

# I keep the small shared helpers here so app.py stays easy to read.

from functools import wraps

from flask import redirect, render_template, session


def apology(message, code=400):
    # I show a plain apology page when something goes wrong.
    def escape(s):
        for old, new in [
            ("-", "--"),
            (" ", "_"),
            ("?", "~"),
            ("%", "~p"),
            ("#", "~h"),
            ("/", "~s"),
            ('"', "''"),
        ]:
            s = s.replace(old, new)
        return s

    return render_template("apology.html", top=code, bottom=escape(message)), code


def login_required(f):
    # I send visitors to the login page when they are not logged in yet.
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get("user_id") is None:
            return redirect("/login")
        return f(*args, **kwargs)

    return decorated_function


def naira(value):
    # I show money in Naira with commas and two decimal places.
    return f"\u20a6{value:,.2f}"

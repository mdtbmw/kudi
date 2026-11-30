# Kudi is my final project for CS50x. I built it to track my own money in Naira.
# I used an AI helper to help me write and check parts of this app.

import csv
import io
import os
from datetime import date

from cs50 import SQL
from flask import Flask, Response, flash, redirect, render_template, request, session
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash

from helpers import apology, login_required, naira

# I keep the categories in one place so the forms and the budget page agree.
EXPENSE_CATEGORIES = ["Food", "Transport", "Housing", "Fun", "Health", "Shopping", "Other"]
INCOME_CATEGORIES = ["Salary", "Gift", "Freelance", "Other"]

# Configure application
app = Flask(__name__)

# I read my secret key from the environment on Render and I only use this
# plain local value when I run the app on my own machine.
app.secret_key = os.environ.get("SECRET_KEY", "kudi-local-dev-only")

# Custom filter
app.jinja_env.filters["naira"] = naira

# Configure session to use filesystem (instead of signed cookies)
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

# Configure CS50 Library to use SQLite database
# I make the database file first if it is missing, because the library needs it to be there.
if not os.path.exists("kudi.db"):
    open("kudi.db", "w").close()
db = SQL("sqlite:///kudi.db")

# I create the tables the first time the app runs so a fresh copy just works.
db.execute("""CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
    username TEXT NOT NULL,
    hash TEXT NOT NULL,
    UNIQUE(username)
)""")
db.execute("""CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
    user_id INTEGER NOT NULL,
    kind TEXT NOT NULL,
    amount NUMERIC NOT NULL,
    category TEXT NOT NULL,
    date TEXT NOT NULL,
    note TEXT,
    created TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL,
    FOREIGN KEY(user_id) REFERENCES users(id)
)""")
db.execute("""CREATE TABLE IF NOT EXISTS budgets (
    id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
    user_id INTEGER NOT NULL,
    category TEXT NOT NULL,
    amount NUMERIC NOT NULL,
    UNIQUE(user_id, category),
    FOREIGN KEY(user_id) REFERENCES users(id)
)""")
db.execute("""CREATE TABLE IF NOT EXISTS goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT NOT NULL,
    user_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    target NUMERIC NOT NULL,
    saved NUMERIC NOT NULL DEFAULT 0,
    UNIQUE(user_id, name),
    FOREIGN KEY(user_id) REFERENCES users(id)
)""")


@app.after_request
def after_request(response):
    # I do not want the browser to show old pages after I log out.
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response


def this_month():
    # I use the year and month as text like 2026-11 so I can match dates in SQL.
    return date.today().strftime("%Y-%m")


def last_months(count):
    # I walk back month by month so the chart always ends with the current month.
    today = date.today()
    year = today.year
    month = today.month
    months = []
    for _ in range(count):
        months.append((year, month))
        month -= 1
        if month == 0:
            month = 12
            year -= 1
    months.reverse()
    return months


@app.route("/")
@login_required
def index():
    # I show the dashboard: balance, this month, budgets, goals and recent activity.
    user_id = session["user_id"]
    month = this_month()
    income = db.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total FROM transactions WHERE user_id = ? AND kind = 'income'",
        user_id,
    )[0]["total"]
    expenses = db.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total FROM transactions WHERE user_id = ? AND kind = 'expense'",
        user_id,
    )[0]["total"]
    month_income = db.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total FROM transactions WHERE user_id = ? AND kind = 'income' AND strftime('%Y-%m', date) = ?",
        user_id,
        month,
    )[0]["total"]
    month_expenses = db.execute(
        "SELECT COALESCE(SUM(amount), 0) AS total FROM transactions WHERE user_id = ? AND kind = 'expense' AND strftime('%Y-%m', date) = ?",
        user_id,
        month,
    )[0]["total"]
    recent = db.execute(
        "SELECT * FROM transactions WHERE user_id = ? ORDER BY date DESC, id DESC LIMIT 10",
        user_id,
    )
    budgets = db.execute("SELECT * FROM budgets WHERE user_id = ? ORDER BY category", user_id)
    for budget in budgets:
        spent = db.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total FROM transactions WHERE user_id = ? AND kind = 'expense' AND category = ? AND strftime('%Y-%m', date) = ?",
            user_id,
            budget["category"],
            month,
        )[0]["total"]
        budget["spent"] = spent
        budget["over"] = spent > budget["amount"]
    goals = db.execute("SELECT * FROM goals WHERE user_id = ? ORDER BY name", user_id)
    for goal in goals:
        if goal["target"] > 0:
            goal["percent"] = min(100, round(goal["saved"] / goal["target"] * 100))
        else:
            goal["percent"] = 0
    chart = []
    for year, month_number in last_months(6):
        label = date(year, month_number, 1).strftime("%b")
        key = f"{year}-{month_number:02d}"
        chart_income = db.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total FROM transactions WHERE user_id = ? AND kind = 'income' AND strftime('%Y-%m', date) = ?",
            user_id,
            key,
        )[0]["total"]
        chart_expenses = db.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total FROM transactions WHERE user_id = ? AND kind = 'expense' AND strftime('%Y-%m', date) = ?",
            user_id,
            key,
        )[0]["total"]
        chart.append({"label": label, "income": chart_income, "expenses": chart_expenses})
    return render_template(
        "index.html",
        balance=income - expenses,
        month_income=month_income,
        month_expenses=month_expenses,
        month=month,
        recent=recent,
        budgets=budgets,
        goals=goals,
        chart=chart,
    )


@app.route("/transactions")
@login_required
def transactions():
    # I let the user search and filter, and I keep the filters in the page address.
    user_id = session["user_id"]
    query = request.args.get("q", "").strip()
    kind = request.args.get("kind", "")
    category = request.args.get("category", "")
    month = request.args.get("month", "")
    sql = "SELECT * FROM transactions WHERE user_id = ?"
    values = [user_id]
    if query:
        sql += " AND (note LIKE ? OR category LIKE ?)"
        values.append("%" + query + "%")
        values.append("%" + query + "%")
    if kind in ("income", "expense"):
        sql += " AND kind = ?"
        values.append(kind)
    if category:
        sql += " AND category = ?"
        values.append(category)
    if month:
        sql += " AND strftime('%Y-%m', date) = ?"
        values.append(month)
    sql += " ORDER BY date DESC, id DESC"
    rows = db.execute(sql, *values)
    categories = sorted({row["category"] for row in db.execute("SELECT DISTINCT category FROM transactions WHERE user_id = ?", user_id)})
    return render_template(
        "transactions.html",
        rows=rows,
        categories=categories,
        q=query,
        kind=kind,
        category=category,
        month=month,
    )


@app.route("/add", methods=["GET", "POST"])
@login_required
def add():
    # I add one transaction. Income adds to my money and an expense takes from it.
    if request.method == "POST":
        kind = request.form.get("kind")
        amount = request.form.get("amount")
        category = request.form.get("category")
        when = request.form.get("date")
        note = request.form.get("note", "").strip()
        if kind not in ("income", "expense"):
            return apology("choose income or expense", 400)
        if not amount:
            return apology("enter an amount", 400)
        try:
            amount = float(amount)
        except ValueError:
            return apology("amount must be a number", 400)
        if amount <= 0:
            return apology("amount must be more than zero", 400)
        if not category:
            return apology("choose a category", 400)
        if not when:
            return apology("choose a date", 400)
        db.execute(
            "INSERT INTO transactions (user_id, kind, amount, category, date, note) VALUES (?, ?, ?, ?, ?, ?)",
            session["user_id"],
            kind,
            amount,
            category,
            when,
            note,
        )
        flash("Saved.")
        return redirect("/transactions")
    return render_template(
        "add.html",
        expense_categories=EXPENSE_CATEGORIES,
        income_categories=INCOME_CATEGORIES,
        today=date.today().isoformat(),
    )


@app.route("/edit/<int:transaction_id>", methods=["GET", "POST"])
@login_required
def edit(transaction_id):
    # I only let a user edit their own transaction.
    rows = db.execute(
        "SELECT * FROM transactions WHERE id = ? AND user_id = ?",
        transaction_id,
        session["user_id"],
    )
    if len(rows) != 1:
        return apology("transaction not found", 404)
    row = rows[0]
    if request.method == "POST":
        kind = request.form.get("kind")
        amount = request.form.get("amount")
        category = request.form.get("category")
        when = request.form.get("date")
        note = request.form.get("note", "").strip()
        if kind not in ("income", "expense"):
            return apology("choose income or expense", 400)
        if not amount:
            return apology("enter an amount", 400)
        try:
            amount = float(amount)
        except ValueError:
            return apology("amount must be a number", 400)
        if amount <= 0:
            return apology("amount must be more than zero", 400)
        if not category or not when:
            return apology("fill in every field", 400)
        db.execute(
            "UPDATE transactions SET kind = ?, amount = ?, category = ?, date = ?, note = ? WHERE id = ? AND user_id = ?",
            kind,
            amount,
            category,
            when,
            note,
            transaction_id,
            session["user_id"],
        )
        flash("Updated.")
        return redirect("/transactions")
    return render_template(
        "edit.html",
        row=row,
        expense_categories=EXPENSE_CATEGORIES,
        income_categories=INCOME_CATEGORIES,
    )


@app.route("/delete/<int:transaction_id>", methods=["POST"])
@login_required
def delete(transaction_id):
    # I delete one transaction and go back to the list.
    db.execute(
        "DELETE FROM transactions WHERE id = ? AND user_id = ?",
        transaction_id,
        session["user_id"],
    )
    flash("Deleted.")
    return redirect("/transactions")


@app.route("/budgets", methods=["GET", "POST"])
@login_required
def budgets():
    # I set a monthly limit for a category and I warn when I go past it.
    user_id = session["user_id"]
    month = this_month()
    if request.method == "POST":
        category = request.form.get("category")
        amount = request.form.get("amount")
        if not category:
            return apology("choose a category", 400)
        if not amount:
            return apology("enter an amount", 400)
        try:
            amount = float(amount)
        except ValueError:
            return apology("amount must be a number", 400)
        if amount <= 0:
            return apology("amount must be more than zero", 400)
        db.execute(
            "INSERT INTO budgets (user_id, category, amount) VALUES (?, ?, ?) ON CONFLICT(user_id, category) DO UPDATE SET amount = excluded.amount",
            user_id,
            category,
            amount,
        )
        flash("Budget saved.")
        return redirect("/budgets")
    rows = db.execute("SELECT * FROM budgets WHERE user_id = ? ORDER BY category", user_id)
    for row in rows:
        spent = db.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total FROM transactions WHERE user_id = ? AND kind = 'expense' AND category = ? AND strftime('%Y-%m', date) = ?",
            user_id,
            row["category"],
            month,
        )[0]["total"]
        row["spent"] = spent
        row["left"] = row["amount"] - spent
        row["over"] = spent > row["amount"]
    return render_template(
        "budgets.html", budgets=rows, categories=EXPENSE_CATEGORIES, month=month
    )


@app.route("/budgets/<int:budget_id>/delete", methods=["POST"])
@login_required
def delete_budget(budget_id):
    # I remove a budget I no longer need.
    db.execute(
        "DELETE FROM budgets WHERE id = ? AND user_id = ?", budget_id, session["user_id"]
    )
    flash("Budget deleted.")
    return redirect("/budgets")


@app.route("/goals", methods=["GET", "POST"])
@login_required
def goals():
    # I save towards something I want, a little at a time.
    user_id = session["user_id"]
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        target = request.form.get("target")
        if not name:
            return apology("give your goal a name", 400)
        if not target:
            return apology("enter a target amount", 400)
        try:
            target = float(target)
        except ValueError:
            return apology("target must be a number", 400)
        if target <= 0:
            return apology("target must be more than zero", 400)
        try:
            db.execute(
                "INSERT INTO goals (user_id, name, target) VALUES (?, ?, ?)",
                user_id,
                name,
                target,
            )
        except ValueError:
            return apology("you already have a goal with that name", 400)
        flash("Goal saved.")
        return redirect("/goals")
    rows = db.execute("SELECT * FROM goals WHERE user_id = ? ORDER BY name", user_id)
    for row in rows:
        if row["target"] > 0:
            row["percent"] = min(100, round(row["saved"] / row["target"] * 100))
        else:
            row["percent"] = 0
        row["left"] = row["target"] - row["saved"]
    return render_template("goals.html", goals=rows)


@app.route("/goals/<int:goal_id>/add", methods=["POST"])
@login_required
def add_to_goal(goal_id):
    # I add money I have put aside to one of my goals.
    amount = request.form.get("amount")
    if not amount:
        return apology("enter an amount", 400)
    try:
        amount = float(amount)
    except ValueError:
        return apology("amount must be a number", 400)
    if amount <= 0:
        return apology("amount must be more than zero", 400)
    db.execute(
        "UPDATE goals SET saved = saved + ? WHERE id = ? AND user_id = ?",
        amount,
        goal_id,
        session["user_id"],
    )
    flash("Added to your goal.")
    return redirect("/goals")


@app.route("/goals/<int:goal_id>/delete", methods=["POST"])
@login_required
def delete_goal(goal_id):
    # I remove a goal I no longer need.
    db.execute(
        "DELETE FROM goals WHERE id = ? AND user_id = ?", goal_id, session["user_id"]
    )
    flash("Goal deleted.")
    return redirect("/goals")


@app.route("/export")
@login_required
def export():
    # I download my transactions as a CSV file so I can keep a copy.
    rows = db.execute(
        "SELECT date, kind, category, amount, note FROM transactions WHERE user_id = ? ORDER BY date DESC, id DESC",
        session["user_id"],
    )
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["date", "type", "category", "amount", "note"])
    for row in rows:
        writer.writerow([row["date"], row["kind"], row["category"], row["amount"], row["note"] or ""])
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=kudi.csv"},
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    # I create an account with a username and a password.
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")
        if not username:
            return apology("enter a username", 400)
        if not password:
            return apology("enter a password", 400)
        if not confirmation:
            return apology("enter your password again", 400)
        if password != confirmation:
            return apology("passwords do not match", 400)
        try:
            user_id = db.execute(
                "INSERT INTO users (username, hash) VALUES (?, ?)",
                username,
                generate_password_hash(password),
            )
        except ValueError:
            return apology("that username is taken", 400)
        session["user_id"] = user_id
        return redirect("/")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    # I log in with my username and password.
    session.clear()
    if request.method == "POST":
        if not request.form.get("username"):
            return apology("enter your username", 403)
        elif not request.form.get("password"):
            return apology("enter your password", 403)
        rows = db.execute(
            "SELECT * FROM users WHERE username = ?", request.form.get("username")
        )
        if len(rows) != 1 or not check_password_hash(
            rows[0]["hash"], request.form.get("password")
        ):
            return apology("wrong username or password", 403)
        session["user_id"] = rows[0]["id"]
        return redirect("/")
    return render_template("login.html")


@app.route("/logout")
def logout():
    # I log out and clear my session.
    session.clear()
    return redirect("/login")

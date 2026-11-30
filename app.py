"""
Personal Expense & Budget Analyzer
==================================
A small Flask website that lets you:
  * set a monthly budget (in Indian Rupees),
  * record expenses,
  * see category-wise spending,
  * monitor how much of the budget is left.

Everything (validation, calculations, budget rules) is done in Python.
The pages are plain HTML + CSS rendered with Jinja2 templates. There is
no JavaScript anywhere in this project.

How money is stored
-------------------
Amounts are stored in the database as whole PAISE (1 rupee = 100 paise),
for example Rs 250.50 is stored as 25050. Whole numbers never suffer from
the rounding errors that decimal numbers (floats) can have, so totals and
the "exactly 100%" budget check are always accurate.

How "monthly" works
-------------------
One budget amount applies to every month. The Dashboard, Category
Analysis, Budget Status and Monthly Summary pages show ONE month at a
time (the current month by default). A "Month" drop-down with a View
button (a normal HTML form, no JavaScript) lets you look at other months.
The "All Expenses" page always lists every recorded expense.
"""

import os
import sqlite3
from contextlib import closing
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from flask import Flask, flash, redirect, render_template, request, url_for

# ---------------------------------------------------------------------------
# App setup and settings
# ---------------------------------------------------------------------------

app = Flask(__name__)

# Flask needs a secret key to use flash messages. For a real deployment you
# would set the SECRET_KEY environment variable instead of using this default.
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-secret-key-change-me")

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "expenses.db")  # created automatically

CATEGORIES = ["Food", "Travel", "Shopping", "Education", "Others"]

MAX_AMOUNT_RUPEES = Decimal("10000000")  # Rs 1 crore upper limit
MIN_DATE = date(2000, 1, 1)              # oldest date we accept
DESCRIPTION_MAX_LENGTH = 100
WARNING_PERCENT = 80                     # warning starts at 80% used


# ---------------------------------------------------------------------------
# Database functions (all SQL uses ? placeholders = parameterized queries)
# ---------------------------------------------------------------------------

def get_connection():
    """Open a connection to the SQLite database file."""
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row  # lets us read columns by name
    return connection


def init_db():
    """Create the tables if they do not exist yet (safe to run every time)."""
    with closing(get_connection()) as connection:
        with connection:  # commits the changes
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS expenses (
                    id           INTEGER PRIMARY KEY AUTOINCREMENT,
                    amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
                    category     TEXT    NOT NULL,
                    expense_date TEXT    NOT NULL,      -- format YYYY-MM-DD
                    description  TEXT    NOT NULL DEFAULT '',
                    created_at   TEXT    NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                -- This table only ever holds ONE row (id = 1): the budget.
                CREATE TABLE IF NOT EXISTS budget (
                    id           INTEGER PRIMARY KEY CHECK (id = 1),
                    amount_paise INTEGER NOT NULL CHECK (amount_paise > 0)
                );
                """
            )


def get_budget():
    """Return the monthly budget in paise, or None if it has not been set."""
    with closing(get_connection()) as connection:
        row = connection.execute(
            "SELECT amount_paise FROM budget WHERE id = 1"
        ).fetchone()
    return row["amount_paise"] if row else None


def save_budget(amount_paise):
    """Insert or replace the single budget row."""
    with closing(get_connection()) as connection:
        with connection:
            connection.execute(
                "INSERT OR REPLACE INTO budget (id, amount_paise) VALUES (1, ?)",
                (amount_paise,),
            )


def insert_expense(amount_paise, category, expense_date, description):
    """Save one new expense."""
    with closing(get_connection()) as connection:
        with connection:
            connection.execute(
                "INSERT INTO expenses (amount_paise, category, expense_date, description) "
                "VALUES (?, ?, ?, ?)",
                (amount_paise, category, expense_date, description),
            )


def get_all_expenses():
    """Return every expense, newest first, as a list of dictionaries."""
    with closing(get_connection()) as connection:
        rows = connection.execute(
            "SELECT id, amount_paise, category, expense_date, description "
            "FROM expenses ORDER BY expense_date DESC, id DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def get_month_totals(month):
    """Return (number of expenses, total paise) for a month like '2026-11'."""
    with closing(get_connection()) as connection:
        row = connection.execute(
            "SELECT COUNT(*) AS count, COALESCE(SUM(amount_paise), 0) AS total "
            "FROM expenses WHERE substr(expense_date, 1, 7) = ?",
            (month,),
        ).fetchone()
    return row["count"], row["total"]


def get_category_totals(month):
    """Return {category: (number of expenses, total paise)} for one month."""
    with closing(get_connection()) as connection:
        rows = connection.execute(
            "SELECT category, COUNT(*) AS count, SUM(amount_paise) AS total "
            "FROM expenses WHERE substr(expense_date, 1, 7) = ? "
            "GROUP BY category",
            (month,),
        ).fetchall()
    return {row["category"]: (row["count"], row["total"]) for row in rows}


def get_recent_expenses(month, limit=5):
    """Return the latest few expenses of one month."""
    with closing(get_connection()) as connection:
        rows = connection.execute(
            "SELECT id, amount_paise, category, expense_date, description "
            "FROM expenses WHERE substr(expense_date, 1, 7) = ? "
            "ORDER BY expense_date DESC, id DESC LIMIT ?",
            (month, limit),
        ).fetchall()
    return [dict(row) for row in rows]


def get_months_with_expenses():
    """Return a list of months (like '2026-11') that have at least one expense."""
    with closing(get_connection()) as connection:
        rows = connection.execute(
            "SELECT DISTINCT substr(expense_date, 1, 7) AS month FROM expenses"
        ).fetchall()
    return [row["month"] for row in rows]


# ---------------------------------------------------------------------------
# Formatting helpers (also available inside templates as filters)
# ---------------------------------------------------------------------------

@app.template_filter("rupees")
def format_rupees(paise):
    """Turn paise into text like Rs 1,23,456.50 using Indian digit grouping."""
    if paise is None:
        return "—"
    sign = "-" if paise < 0 else ""
    rupees, remainder = divmod(abs(paise), 100)
    digits = str(rupees)
    if len(digits) > 3:
        # The last 3 digits stay together, the rest are grouped in pairs.
        head, tail = digits[:-3], digits[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        digits = ",".join(groups) + "," + tail
    return f"{sign}₹{digits}.{remainder:02d}"


@app.template_filter("pretty_date")
def pretty_date(iso_date):
    """Turn '2026-11-30' into '30 Nov 2026'."""
    try:
        return datetime.strptime(iso_date, "%Y-%m-%d").strftime("%d %b %Y")
    except (ValueError, TypeError):
        return iso_date


def month_label(month):
    """Turn '2026-11' into 'November 2026'."""
    return datetime.strptime(month, "%Y-%m").strftime("%B %Y")


def current_month():
    """Return this month as text, e.g. '2026-11'."""
    return date.today().strftime("%Y-%m")


def parse_month(text):
    """Return the month from the URL if it is valid, else the current month."""
    try:
        datetime.strptime(text or "", "%Y-%m")
        return text
    except ValueError:
        return current_month()


# ---------------------------------------------------------------------------
# Validation functions
# Each one returns (clean_value, error_message). If the input is fine the
# error is None. If not, the clean value is None.
# ---------------------------------------------------------------------------

def parse_amount(raw_text, field_name):
    """
    Check a money amount typed by the user and convert it to paise.

    Rejects: empty text, non-numbers, NaN/Infinity, zero, negatives, amounts
    above the limit, and amounts smaller than one paisa.
    """
    text = (raw_text or "").strip().replace(",", "").replace("₹", "")
    if not text:
        return None, f"{field_name} is required. Please enter a number."

    try:
        value = Decimal(text)
    except InvalidOperation:
        return None, f"{field_name} must be a valid number (for example 1500 or 249.50)."

    if not value.is_finite():  # blocks the special values NaN and Infinity
        return None, f"{field_name} must be a valid number (for example 1500 or 249.50)."
    if value <= 0:
        return None, f"{field_name} must be greater than zero."
    if value > MAX_AMOUNT_RUPEES:
        return None, f"{field_name} cannot be more than ₹1,00,00,000."

    # Round to 2 decimal places and convert rupees -> paise (whole number).
    paise = int((value * 100).to_integral_value(rounding=ROUND_HALF_UP))
    if paise <= 0:
        return None, f"{field_name} must be at least ₹0.01."
    return paise, None


def parse_expense_date(raw_text):
    """Check that the date looks like YYYY-MM-DD, is real, and is not in the future."""
    text = (raw_text or "").strip()
    if not text:
        return None, "Date is required."
    try:
        parsed = datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return None, "Date is not valid. Please pick a real date (YYYY-MM-DD)."
    if parsed.isoformat() != text:
        return None, "Date is not valid. Please pick a real date (YYYY-MM-DD)."
    if parsed > date.today():
        return None, "Date cannot be in the future."
    if parsed < MIN_DATE:
        return None, "Date cannot be before 1 January 2000."
    return text, None


def validate_expense_form(form):
    """
    Validate the whole Add Expense form.
    Returns (clean_data, list_of_error_messages). clean_data is None if
    there is at least one error.
    """
    errors = []

    amount_paise, error = parse_amount(form["amount"], "Amount")
    if error:
        errors.append(error)

    category = form["category"].strip()
    if category not in CATEGORIES:
        errors.append("Please choose a valid category from the list.")

    expense_date, error = parse_expense_date(form["date"])
    if error:
        errors.append(error)

    description = form["description"].strip()
    if len(description) > DESCRIPTION_MAX_LENGTH:
        errors.append(f"Description must be {DESCRIPTION_MAX_LENGTH} characters or fewer.")

    if errors:
        return None, errors

    return {
        "amount_paise": amount_paise,
        "category": category,
        "expense_date": expense_date,
        "description": description,
    }, []


# ---------------------------------------------------------------------------
# Calculation functions
# ---------------------------------------------------------------------------

def get_budget_status(budget_paise, spent_paise):
    """
    Work out how the spending compares with the budget.

    Rules (from the project brief):
      below 80%            -> "safe"      (within budget)
      80% to below 100%    -> "warning"
      exactly 100%         -> "full"      (budget fully used)
      above 100%           -> "exceeded"

    The comparisons use whole paise (integers), so "exactly 100%" is exact.
    Returns a dictionary used by the templates.
    """
    if not budget_paise:
        return {
            "level": "none",
            "title": "No budget set",
            "message": "Set your monthly budget to start tracking how much is left.",
            "percent": 0.0,
            "bar_percent": 0.0,
        }

    # Percentage used, with one decimal place. We round DOWN while the budget
    # is not exceeded (so 99.99% never shows as 100%) and UP once it is
    # exceeded (so 100.01% never shows as 100%).
    if spent_paise <= budget_paise:
        percent = (spent_paise * 1000 // budget_paise) / 10
    else:
        percent = ((spent_paise * 1000 + budget_paise - 1) // budget_paise) / 10

    remaining = budget_paise - spent_paise

    if spent_paise > budget_paise:
        level = "exceeded"
        title = "Budget exceeded"
        message = (
            f"You have exceeded your budget by {format_rupees(-remaining)} "
            f"({percent:.1f}% of the budget used)."
        )
    elif spent_paise == budget_paise:
        level = "full"
        title = "Budget fully used"
        message = "You have used 100% of your budget. Nothing is left for this month."
    elif spent_paise * 100 >= WARNING_PERCENT * budget_paise:
        level = "warning"
        title = "Budget warning"
        message = (
            f"You have used {percent:.1f}% of your budget. "
            f"Only {format_rupees(remaining)} is left."
        )
    else:
        level = "safe"
        title = "Within budget"
        message = (
            f"You have used {percent:.1f}% of your budget. "
            f"Your spending is within budget."
        )

    return {
        "level": level,
        "title": title,
        "message": message,
        "percent": percent,
        "bar_percent": min(percent, 100.0),
    }


def build_summary(month, budget_paise, count, spent_paise, category_data, recent):
    """Combine the raw numbers for one month into one dictionary for the templates."""
    categories = []
    for name in CATEGORIES:
        category_count, category_total = category_data.get(name, (0, 0))
        share = round(category_total * 100 / spent_paise, 1) if spent_paise else 0
        categories.append(
            {
                "name": name,
                "count": category_count,
                "total_paise": category_total,
                "share": share,
            }
        )

    return {
        "month": month,
        "month_label": month_label(month),
        "has_budget": budget_paise is not None,
        "budget_paise": budget_paise,
        "spent_paise": spent_paise,
        "remaining_paise": (budget_paise - spent_paise) if budget_paise else None,
        "count": count,
        "status": get_budget_status(budget_paise, spent_paise),
        "categories": categories,
        "recent": recent,
    }


def load_summary(month):
    """
    Read everything for one month from the database and build the summary.
    If the database fails, show an error message and return an empty summary
    so the page still opens instead of crashing.
    """
    try:
        budget_paise = get_budget()
        count, spent_paise = get_month_totals(month)
        category_data = get_category_totals(month)
        recent = get_recent_expenses(month)
        return build_summary(month, budget_paise, count, spent_paise, category_data, recent)
    except sqlite3.Error as error:
        app.logger.error("Database error: %s", error)
        flash("Sorry, the data could not be read from the database. Please try again.", "error")
        return build_summary(month, None, 0, 0, {}, [])


def get_month_options(selected_month):
    """Build the options for the Month drop-down (newest first)."""
    try:
        months = set(get_months_with_expenses())
    except sqlite3.Error as error:
        app.logger.error("Database error: %s", error)
        months = set()
    months.add(current_month())
    months.add(selected_month)
    return [{"value": m, "label": month_label(m)} for m in sorted(months, reverse=True)]


def render_month_page(template_name):
    """Shared code for the four pages that show one month of data."""
    month = parse_month(request.args.get("month"))
    return render_template(
        template_name,
        s=load_summary(month),
        months=get_month_options(month),
        selected_month=month,
    )


# ---------------------------------------------------------------------------
# Routes (one for each page / feature)
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Dashboard: budget, spending, percentage used, alerts, recent transactions."""
    return render_month_page("index.html")


@app.route("/set-budget", methods=["GET", "POST"])
def set_budget():
    """Show the budget form (GET) or validate and save the budget (POST)."""
    form_value = ""

    if request.method == "POST":
        form_value = request.form.get("budget", "")
        amount_paise, error = parse_amount(form_value, "Budget")

        if error:
            flash(error, "error")
        else:
            try:
                save_budget(amount_paise)
            except sqlite3.Error as db_error:
                app.logger.error("Database error: %s", db_error)
                flash("Sorry, the budget could not be saved. Please try again.", "error")
            else:
                flash(f"Success! Your monthly budget is now {format_rupees(amount_paise)}.", "success")
                return redirect(url_for("index"))

    try:
        current_budget = get_budget()
    except sqlite3.Error as db_error:
        app.logger.error("Database error: %s", db_error)
        current_budget = None

    return render_template(
        "set_budget.html", current_budget=current_budget, form_value=form_value
    )


@app.route("/add-expense", methods=["GET", "POST"])
def add_expense():
    """Show the expense form (GET) or validate and save a new expense (POST)."""
    # Values shown in the form. On an error they are filled in again so the
    # user does not have to retype everything.
    form = {
        "amount": "",
        "category": "",
        "date": date.today().isoformat(),
        "description": "",
    }

    if request.method == "POST":
        form = {
            "amount": request.form.get("amount", ""),
            "category": request.form.get("category", ""),
            "date": request.form.get("date", ""),
            "description": request.form.get("description", ""),
        }
        clean, errors = validate_expense_form(form)

        if errors:
            for message in errors:
                flash(message, "error")
        else:
            try:
                insert_expense(
                    clean["amount_paise"],
                    clean["category"],
                    clean["expense_date"],
                    clean["description"],
                )
            except sqlite3.Error as db_error:
                app.logger.error("Database error: %s", db_error)
                flash("Sorry, the expense could not be saved. Please try again.", "error")
            else:
                flash(
                    f"Expense of {format_rupees(clean['amount_paise'])} added to {clean['category']}.",
                    "success",
                )
                return redirect(url_for("expenses"))

    return render_template(
        "add_expense.html",
        categories=CATEGORIES,
        form=form,
        today=date.today().isoformat(),
    )


@app.route("/expenses")
def expenses():
    """List every recorded expense in a table."""
    try:
        all_expenses = get_all_expenses()
    except sqlite3.Error as error:
        app.logger.error("Database error: %s", error)
        flash("Sorry, the expenses could not be read from the database.", "error")
        all_expenses = []

    total_paise = sum(item["amount_paise"] for item in all_expenses)
    return render_template(
        "expenses.html", expenses=all_expenses, total_paise=total_paise
    )


@app.route("/category-analysis")
def category_analysis():
    """Total spending for each category (for the chosen month)."""
    return render_month_page("category_analysis.html")


@app.route("/budget-status")
def budget_status():
    """Budget, spending, remaining amount, percentage and the status alert."""
    return render_month_page("budget_status.html")


@app.route("/summary")
def summary():
    """Monthly summary: counts, totals, category totals and budget status."""
    return render_month_page("summary.html")


@app.errorhandler(404)
def page_not_found(error):
    """If someone opens a page that does not exist, send them to the dashboard."""
    flash("That page does not exist. You have been taken to the dashboard.", "error")
    return redirect(url_for("index"))


# Create the database tables when the app starts.
init_db()

if __name__ == "__main__":
    # debug=True reloads the server when you edit files. Fine for learning
    # and for a college demo, but never use it on a public server.
    app.run(debug=True)

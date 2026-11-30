# Personal Expense & Budget Analyzer

A fintech-style budgeting website built with **Python (Flask)**, **HTML**, **CSS** and **SQLite**.
You set a monthly budget in Indian Rupees (₹), record expenses, and the app shows your
category-wise spending and how much of the budget is left.

**There is no JavaScript anywhere in this project.** Every page is plain HTML + CSS rendered by
Flask/Jinja2, and all validation and calculations are done in Python.

---

## 1. Features

| Page | URL | What it does |
|------|-----|--------------|
| Dashboard | `/` | Budget, total expenses, remaining budget, % used, number of transactions, budget alert, recent transactions |
| Set Budget | `/set-budget` | Form to set the monthly budget (validated, success message) |
| Add Expense | `/add-expense` | Form: amount, category dropdown, date, description (fully validated) |
| All Expenses | `/expenses` | Table of every recorded expense, with an empty-state message |
| Category Analysis | `/category-analysis` | Total per category, overall total, CSS progress bars |
| Budget Status | `/budget-status` | Budget, spent, remaining, % used and the status alert |
| Monthly Summary | `/summary` | Expense count, total spent, category totals, budget status |

**Budget status rules**

| Spending | Result |
|----------|--------|
| Below 80% of budget | Green: within budget |
| 80% or more, but below 100% | Amber: warning |
| Exactly 100% | Orange: budget fully used |
| Above 100% | Red: budget exceeded |

**Validation (all done in Python)**

- Amounts must be real numbers greater than zero. Text, empty values, `NaN`, `Infinity`, negatives, zero, amounts above ₹1,00,00,000 and amounts below ₹0.01 are rejected.
- The category must be one of: Food, Travel, Shopping, Education, Others.
- The date must be a real calendar date (`YYYY-MM-DD`), not in the future, and not before 1 January 2000.
- The description is optional, with a maximum of 100 characters.

---

## 2. Project structure

```
personal-expense-budget-analyzer/
├── app.py                  # Flask app: routes, database, validation, calculations
├── requirements.txt        # Python packages (just Flask)
├── README.md               # This file
├── .gitignore              # Keeps venv, cache and database files out of Git
├── templates/              # Jinja2 HTML templates
│   ├── base.html           # Shared layout: sidebar, flash messages, month picker
│   ├── index.html          # Dashboard
│   ├── set_budget.html
│   ├── add_expense.html
│   ├── expenses.html
│   ├── category_analysis.html
│   ├── budget_status.html
│   └── summary.html
└── static/
    └── style.css           # All styling (pure CSS)
```

`expenses.db` (the SQLite database) is created automatically the first time you run the app.
It is listed in `.gitignore`, so it is not uploaded to GitHub.

---

## 3. Install and run (step by step)

### What you need

- **Python 3.9 or newer** (tested with Python 3.13 and Flask 3.1).
  Check with `python --version` (Windows) or `python3 --version` (macOS/Linux).
- **VS Code** (optional but recommended) with the *Python* extension by Microsoft.

### Step 1: Open the project in VS Code

1. Open VS Code → **File → Open Folder…** → choose the `personal-expense-budget-analyzer` folder.
2. Open the built-in terminal: **Terminal → New Terminal**.

### Step 2: Create a virtual environment

A virtual environment keeps this project's packages separate from the rest of your computer.

**Windows (PowerShell or Command Prompt)**
```
python -m venv venv
venv\Scripts\activate
```
If PowerShell says *"running scripts is disabled"*, run this once and try again:
`Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`

**macOS / Linux**
```
python3 -m venv venv
source venv/bin/activate
```

When it works, you will see `(venv)` at the start of the terminal line.

### Step 3: Install Flask

```
pip install -r requirements.txt
```
(This is the same as `pip install Flask`.) Check it worked with `pip show flask`.

### Step 4: Tell VS Code to use the virtual environment (optional)

Press `Ctrl+Shift+P` (macOS: `Cmd+Shift+P`) → **Python: Select Interpreter** → choose the one
inside the `venv` folder.

### Step 5: Run the website

```
python app.py
```
(on macOS/Linux you may need `python3 app.py`)

Open **http://127.0.0.1:5000** in your browser. Press `Ctrl+C` in the terminal to stop the server.

You can also run it with `flask run`, which does the same thing.

> **Port already in use?** On macOS, port 5000 is sometimes taken by AirPlay. Change the last
> line of `app.py` to `app.run(debug=True, port=5001)` and open `http://127.0.0.1:5001`.

---

## 4. How to test every feature

Open the site and follow this checklist from top to bottom. A fresh start (no `expenses.db`) is best.
To start fresh, stop the server and delete the `expenses.db` file.

### A. Empty state
| Action | Expected result |
|--------|-----------------|
| Open **Dashboard** | Grey notice "No budget set", ₹0.00 totals, "No transactions recorded" |
| Open **All Expenses** | "No expenses have been recorded yet." |

### B. Set Monthly Budget (`Set Budget` in the sidebar)
| You type | Expected result |
|----------|-----------------|
| *(empty)* | Red message: "Budget is required. Please enter a number." |
| `abc` | Red message: "Budget must be a valid number…" |
| `-500` or `0` | Red message: "Budget must be greater than zero." |
| `NaN` | Red message: "Budget must be a valid number…" |
| `1000` | Green message "Success! Your monthly budget is now ₹1,000.00." and you are taken to the Dashboard |

Use **1000** as the budget for the next steps.

### C. Add Expense: invalid input
| You enter | Expected result |
|-----------|-----------------|
| Amount `abc`, category chosen | "Amount must be a valid number…" (the form keeps what you typed) |
| Amount `-5` | "Amount must be greater than zero." |
| Amount `0` | "Amount must be greater than zero." |
| Amount left empty | "Amount is required…" |
| Category left on "Choose a category" | "Please choose a valid category from the list." |
| Date field cleared | "Date is required." |
| A date in the future (type it in) | "Date cannot be in the future." |
| Several mistakes at once | One red message per mistake |

### D. Add Expense: valid input and the four budget levels
Add these expenses one by one (date = today, any description). After each, open **Budget Status**:

| Add | Total spent | % used | Expected status |
|-----|------------|--------|-----------------|
| ₹500, Food | ₹500.00 | 50.0% | Green "Within budget" |
| ₹300, Travel | ₹800.00 | 80.0% | Amber "Budget warning" (exactly 80% counts as warning) |
| ₹200, Others | ₹1,000.00 | 100.0% | Orange "Budget fully used" |
| ₹1, Shopping | ₹1,001.00 | 100.1% | Red "Budget exceeded", over by ₹1.00 |

Each successful save shows a green message and takes you to **All Expenses**.

### E. Other pages
| Page | Expected result |
|------|-----------------|
| **All Expenses** | Table with date, category, description and amount, newest first, and a total row |
| **Category Analysis** | Food ₹500.00, Travel ₹300.00, Others ₹200.00, Shopping ₹1.00, Education ₹0.00; overall total ₹1,001.00; coloured progress bars |
| **Monthly Summary** | Number of expenses (4), total ₹1,001.00, category table, budget status |
| **Dashboard** | Budget ₹1,000.00, total ₹1,001.00, remaining **-₹1.00** (shown in red), 100.1% used, 4 transactions, red alert |

### F. Month filter
Add an expense dated in an earlier month (for example `2026-10-15`). On the Dashboard, Category
Analysis, Budget Status or Monthly Summary page, pick that month in the **Month** drop-down and
press **View**. Only that month's expenses are counted. **All Expenses** always shows everything.

### G. Data is saved
Stop the server (`Ctrl+C`), start it again with `python app.py`. All your expenses and the budget
are still there, because they are stored in SQLite.

### H. No JavaScript
Right-click the page → **View Page Source**. There is no `<script>` tag. In the project, search
(`Ctrl+Shift+F` in VS Code) for `script`: it only appears in comments.

---

## 5. How it works (useful for your viva)

**Request flow.** The browser sends a request to a Flask *route* (for example `/add-expense`).
The route reads the form, validates it with a Python function, saves it with SQL, then either
shows an error message or redirects to another page. The page itself is an HTML template filled in
by **Jinja2** (`{{ value }}`, `{% for %}`, `{% if %}`).

**Post/Redirect/Get.** After a successful form submission the route *redirects* instead of
rendering a page. That stops the browser from re-submitting the form (and creating a duplicate
expense) if you press refresh.

**Flash messages.** `flash("text", "success")` stores a message for the next page. `base.html` shows
all messages in green (success) or red (error).

**SQLite and safe queries.** There are two tables: `expenses` and `budget` (one row only). Every SQL
statement uses `?` placeholders, for example
`INSERT INTO expenses (...) VALUES (?, ?, ?, ?)`, which prevents SQL injection.

**Money is stored as whole paise.** ₹250.50 is stored as `25050`. Decimal numbers (floats) can
produce results like `0.1 + 0.2 = 0.30000000000000004`; whole numbers cannot. This is what makes the
totals and the "exactly 100%" check accurate. Amounts are converted back to rupees only for display
(the `rupees` filter, which also uses Indian digit grouping like ₹1,23,456.50).

**Why the amount field is a text box, not a number box.** A browser's number box would block bad
input before it reached Python. Here the *server* does the validation (as the project requires),
so the check can be demonstrated and tested.

**Budget logic** is in `get_budget_status()` in `app.py`. It compares paise values with integers,
so 80% and 100% are exact.

**Monthly view.** One budget amount applies to every month. The Dashboard, Category Analysis, Budget
Status and Monthly Summary pages show one month at a time (current month by default), chosen with a
normal HTML form (`GET /?month=2026-11`) and no JavaScript.

**Error handling.** Database calls are wrapped in `try / except sqlite3.Error`. If the database
fails, the user sees a red message instead of a crash. A missing page (404) redirects to the Dashboard.

**HTML escaping.** Jinja2 escapes everything it prints, so a description like `<b>hi</b>` is shown as
text and cannot inject HTML.

### Likely viva questions
- *Why Flask?* A small, beginner-friendly framework: routes + templates with very little setup.
- *Where is the data stored?* In `expenses.db` (SQLite), so it survives restarting the server.
- *How do you avoid SQL injection?* Parameterized queries (`?`).
- *Why store paise as integers?* To avoid floating-point rounding errors.
- *How do you do this without JavaScript?* HTML forms send data to Flask routes; Python does all the work; CSS draws the progress bars.

---

## 6. Limitations (honest list)

- Single user, no login. Anyone who can open the site sees the same data.
- You can add expenses but **not edit or delete** them. (To reset, delete `expenses.db`.)
- There is one budget amount for all months (not a separate budget per month).
- No CSRF protection (fine for a local college project; a public site would add Flask-WTF).
- `debug=True` and a default secret key are for local development only. Do not deploy as-is.

---

## 7. Upload to your GitHub repository

Your repository: <https://github.com/Bhumii24/Personal-Expense-Budget-Analyzer>

You need **Git** installed (`git --version` to check; download from <https://git-scm.com> if not).

### Authentication (read this first)
GitHub does not accept your account password for `git push`. When Git asks you to sign in, either:
- use the browser sign-in window that Git Credential Manager opens (easiest on Windows/macOS), or
- use a **Personal Access Token** as the password (GitHub → Settings → Developer settings → Personal access tokens), or
- use VS Code's **Source Control** panel / GitHub Desktop, which handle sign-in for you.

### Option A (recommended): clone the repo, copy the files in

This is the safest way, because Git already knows about anything that is in the repository.

```
cd ~/Desktop
git clone https://github.com/Bhumii24/Personal-Expense-Budget-Analyzer.git
```

1. Copy **all the project files** (`app.py`, `requirements.txt`, `README.md`, `.gitignore`,
   the `templates` folder and the `static` folder) into the cloned `Personal-Expense-Budget-Analyzer`
   folder. Do **not** copy `venv`, `__pycache__` or `expenses.db`.
2. If your repository already contains **old project files** (for example old JavaScript files)
   that you no longer want, delete them from the folder now.
3. Then run:

```
cd Personal-Expense-Budget-Analyzer
git status
git add .
git commit -m "Convert project to a Flask website (Python, HTML, CSS, SQLite)"
git push origin main
```

`git status` should list only the project files, not `venv/`, `__pycache__/` or `expenses.db`.
If your branch is called `master` instead of `main`, use `git push origin master`
(`git branch` shows the name).

### Option B: use the project folder you already have

Run these inside the `personal-expense-budget-analyzer` folder:

```
git init
git add .
git commit -m "Convert project to a Flask website (Python, HTML, CSS, SQLite)"
git branch -M main
git remote add origin https://github.com/Bhumii24/Personal-Expense-Budget-Analyzer.git
git pull origin main --allow-unrelated-histories
git push -u origin main
```

- `git pull … --allow-unrelated-histories` merges in whatever is already on GitHub. If Git opens a
  text editor for a merge message, just save and close it. If it reports a **conflict** (for example
  in `README.md`), open the file in VS Code, keep the version you want, then run
  `git add .` and `git commit`.
- If you get *"remote origin already exists"*, run
  `git remote set-url origin https://github.com/Bhumii24/Personal-Expense-Budget-Analyzer.git` instead of `git remote add`.

### Check it worked
Refresh the repository page on GitHub. You should see `app.py`, `templates/`, `static/` and the
README. You should **not** see `venv/`, `__pycache__/` or `expenses.db`.

### Updating GitHub later
```
git add .
git commit -m "Describe what you changed"
git push
```

---

## 8. Troubleshooting

| Problem | Fix |
|---------|-----|
| `ModuleNotFoundError: No module named 'flask'` | Activate the virtual environment (`(venv)` must show) and run `pip install -r requirements.txt` |
| `python` is not recognised (Windows) | Reinstall Python and tick **Add Python to PATH**, or try `py app.py` |
| `Address already in use` | Another program uses port 5000. Use `port=5001` (see Step 5) |
| Page looks unstyled | Hard refresh with `Ctrl+F5`; make sure `static/style.css` exists |
| Want to start with empty data | Stop the server and delete `expenses.db` |

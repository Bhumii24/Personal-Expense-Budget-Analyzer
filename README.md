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

Open **http://127.0.0.1:5000** in your browser. Press `Ctrl+C` in the terminal to stop the server.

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

## 6. Limitations (honest list)

- Single user, no login. Anyone who can open the site sees the same data.
- You can add expenses but **not edit or delete** them. (To reset, delete `expenses.db`.)
- There is one budget amount for all months (not a separate budget per month).
- No CSRF protection (fine for a local college project; a public site would add Flask-WTF).
- `debug=True` and a default secret key are for local development only. Do not deploy as-is.


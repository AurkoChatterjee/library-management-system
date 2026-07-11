# Library Management System

A small-scale library circulation system built for a BTech CSE project —
Flask + SQLite backend, server-rendered frontend with a design language
drawn from an actual library circulation desk (catalog cards, call numbers,
due-date stamps) rather than a generic admin template.

## Features

- Admin sign-in (session-based, via Flask-Login)
- Book catalog: add, edit, remove, search, filter by category
- Member management: enroll, edit, remove, search by name/roll number
- Circulation: issue a book (14-day loan period), check books back in
- Automatic fine calculation for overdue returns (₹2/day, configurable)
- Dashboard with live stats: copies on shelf, on loan, overdue, member count

## Tech stack

- Python 3.13 compatible (no version-specific syntax used)
- Flask 3, Flask-SQLAlchemy, Flask-Login
- SQLite (zero setup — the database is a single file)
- No JS framework — plain server-rendered HTML/CSS

## Setup

```bash
# 1. Create and activate a virtual environment (optional but recommended)
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create the database and load demo data
python seed.py

# 4. Run the app
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

### Demo login

| Username    | Password    |
|-------------|-------------|
| `librarian` | `library123` |

The seed script also loads 10 sample books, 4 sample members, and a few
sample loans (including one overdue) so the dashboard isn't empty on first
run.

## Project structure

```
library-management/
├── app.py                 # Routes / application logic
├── models.py               # SQLAlchemy models (Admin, Book, Member, Transaction)
├── seed.py                  # One-time script: creates DB + demo data
├── requirements.txt
├── instance/
│   └── library.db           # Created after running seed.py (git-ignored)
├── static/
│   ├── css/style.css        # Full design system
│   └── img/                 # Drop Aurko.jpg here for the About page
└── templates/
    ├── base.html            # Shell + sidebar nav
    ├── login.html
    ├── dashboard.html
    ├── books.html            # Catalog grid
    ├── book_form.html        # Add / edit book
    ├── members.html
    ├── member_form.html      # Add / edit member
    ├── issue.html             # Issue a book
    ├── transactions.html      # Loans & returns, check-in
    └── about.html              # About the creator
```

## Adding your photo

The "About" page (`/about`) looks for a photo at `static/img/Aurko.jpg`. Drop
your photo into that folder with exactly that filename and it'll appear
automatically — no code changes needed. If the file isn't there, the page
falls back to a plain initials badge instead of a broken image.

## Resetting the data

Re-run `python seed.py` at any time — it drops and recreates all tables,
so you'll get a clean demo state again.

## Notes for the project report

- **Loan period**: 14 days, set as `LOAN_PERIOD_DAYS` in `models.py`.
- **Fine rate**: ₹2/day overdue, set as `FINE_PER_DAY` in `models.py`.
- A book's `total_copies` can't be edited below however many copies are
  currently on loan — this is enforced in `app.py`.
- A book with copies still on loan, or a member with active loans, can't
  be deleted — this protects the transaction history's referential
  integrity (both are enforced in `app.py`).
- To swap SQLite for MySQL/Postgres later, only `SQLALCHEMY_DATABASE_URI`
  in `app.py` needs to change.

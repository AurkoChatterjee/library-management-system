from datetime import date, timedelta
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

# Fine charged per day once a book is overdue (₹)
FINE_PER_DAY = 2
LOAN_PERIOD_DAYS = 14


class Admin(UserMixin, db.Model):
    __tablename__ = "admins"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)


class Book(db.Model):
    __tablename__ = "books"

    id = db.Column(db.Integer, primary_key=True)
    call_number = db.Column(db.String(20), unique=True, nullable=False)  # e.g. CSE-014
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(150), nullable=False)
    isbn = db.Column(db.String(20))
    category = db.Column(db.String(80), nullable=False)
    total_copies = db.Column(db.Integer, nullable=False, default=1)
    available_copies = db.Column(db.Integer, nullable=False, default=1)

    transactions = db.relationship("Transaction", backref="book", lazy=True)

    @property
    def is_available(self):
        return self.available_copies > 0

    @property
    def status_label(self):
        if self.available_copies == 0:
            return "All copies out"
        if self.available_copies < self.total_copies:
            return f"{self.available_copies} of {self.total_copies} on shelf"
        return "On shelf"


class Member(db.Model):
    __tablename__ = "members"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    roll_no = db.Column(db.String(30), unique=True, nullable=False)
    branch = db.Column(db.String(80))
    email = db.Column(db.String(120))
    phone = db.Column(db.String(20))
    joined_on = db.Column(db.Date, default=date.today)

    transactions = db.relationship("Transaction", backref="member", lazy=True)

    @property
    def active_loans(self):
        return [t for t in self.transactions if t.return_date is None]


class Transaction(db.Model):
    __tablename__ = "transactions"

    id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.Integer, db.ForeignKey("books.id"), nullable=False)
    member_id = db.Column(db.Integer, db.ForeignKey("members.id"), nullable=False)
    issue_date = db.Column(db.Date, default=date.today, nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    return_date = db.Column(db.Date, nullable=True)
    fine_paid = db.Column(db.Integer, default=0)  # rupees collected at return time

    @staticmethod
    def new_due_date():
        return date.today() + timedelta(days=LOAN_PERIOD_DAYS)

    @property
    def is_returned(self):
        return self.return_date is not None

    @property
    def is_overdue(self):
        if self.is_returned:
            return False
        return date.today() > self.due_date

    @property
    def days_overdue(self):
        if not self.is_overdue:
            return 0
        return (date.today() - self.due_date).days

    @property
    def running_fine(self):
        """Fine as of today, whether or not the book has been returned yet."""
        if self.is_returned:
            return self.fine_paid
        return self.days_overdue * FINE_PER_DAY

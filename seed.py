"""
Creates the SQLite database and fills it with demo data so the app is
usable (and demoable) the moment it's set up.

Run once:  python seed.py
"""
from datetime import date, timedelta

from app import app
from models import db, Admin, Book, Member, Transaction

DEMO_BOOKS = [
    ("CSE-001", "Introduction to Algorithms", "Cormen, Leiserson, Rivest, Stein", "9780262046305", "Algorithms", 3),
    ("CSE-002", "Operating System Concepts", "Silberschatz, Galvin, Gagne", "9781119800361", "Operating Systems", 2),
    ("CSE-003", "Computer Networks", "Andrew S. Tanenbaum", "9780132126953", "Networks", 2),
    ("CSE-004", "Database System Concepts", "Silberschatz, Korth, Sudarshan", "9780078022159", "Databases", 3),
    ("CSE-005", "Design Patterns", "Gamma, Helm, Johnson, Vlissides", "9780201633610", "Software Engineering", 1),
    ("CSE-006", "Artificial Intelligence: A Modern Approach", "Russell, Norvig", "9780134610993", "AI/ML", 2),
    ("CSE-007", "Compilers: Principles, Techniques, Tools", "Aho, Lam, Sethi, Ullman", "9780321486813", "Compilers", 1),
    ("CSE-008", "Computer Organization and Design", "Patterson, Hennessy", "9780128203316", "Architecture", 2),
    ("MTH-001", "Discrete Mathematics and Its Applications", "Kenneth H. Rosen", "9781259676512", "Mathematics", 2),
    ("GEN-001", "The Pragmatic Programmer", "Hunt, Thomas", "9780135957059", "Software Engineering", 2),
]

DEMO_MEMBERS = [
    ("Aarav Sharma", "21BCS001", "CSE", "aarav.sharma@vitbhopal.ac.in", "9876500001"),
    ("Diya Patel", "21BCS014", "CSE", "diya.patel@vitbhopal.ac.in", "9876500002"),
    ("Kabir Singh", "22BCS027", "CSE", "kabir.singh@vitbhopal.ac.in", "9876500003"),
    ("Meera Iyer", "21BCS041", "CSE", "meera.iyer@vitbhopal.ac.in", "9876500004"),
]

with app.app_context():
    db.drop_all()
    db.create_all()

    admin = Admin(username="librarian")
    admin.set_password("library123")
    db.session.add(admin)

    for call_number, title, author, isbn, category, copies in DEMO_BOOKS:
        db.session.add(Book(
            call_number=call_number, title=title, author=author, isbn=isbn,
            category=category, total_copies=copies, available_copies=copies,
        ))

    for name, roll_no, branch, email, phone in DEMO_MEMBERS:
        db.session.add(Member(name=name, roll_no=roll_no, branch=branch, email=email, phone=phone))

    db.session.commit()

    # Issue a few books so the dashboard and transactions page aren't empty,
    # including one overdue example.
    book1 = Book.query.filter_by(call_number="CSE-001").first()
    book2 = Book.query.filter_by(call_number="CSE-005").first()
    book3 = Book.query.filter_by(call_number="CSE-006").first()
    member1 = Member.query.filter_by(roll_no="21BCS001").first()
    member2 = Member.query.filter_by(roll_no="21BCS014").first()

    loan_overdue = Transaction(
        book_id=book2.id, member_id=member1.id,
        issue_date=date.today() - timedelta(days=20),
        due_date=date.today() - timedelta(days=6),
    )
    book2.available_copies -= 1

    loan_active = Transaction(
        book_id=book1.id, member_id=member2.id,
        issue_date=date.today() - timedelta(days=3),
        due_date=date.today() + timedelta(days=11),
    )
    book1.available_copies -= 1

    loan_returned = Transaction(
        book_id=book3.id, member_id=member1.id,
        issue_date=date.today() - timedelta(days=30),
        due_date=date.today() - timedelta(days=16),
        return_date=date.today() - timedelta(days=18),
        fine_paid=0,
    )

    db.session.add_all([loan_overdue, loan_active, loan_returned])
    db.session.commit()

    print("Database created at instance/library.db")
    print("Demo login -> username: librarian   password: library123")

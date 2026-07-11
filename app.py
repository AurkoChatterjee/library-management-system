import os
from datetime import date

from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import (
    LoginManager, login_user, logout_user, login_required, current_user
)

from models import db, Admin, Book, Member, Transaction, FINE_PER_DAY

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

app = Flask(__name__)
app.config["SECRET_KEY"] = "change-this-secret-key-before-deploying"
app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///" + os.path.join(BASE_DIR, "instance", "library.db")
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Please sign in to reach the circulation desk."


@login_manager.user_loader
def load_admin(admin_id):
    return db.session.get(Admin, int(admin_id))


# --------------------------------------------------------------------------
# Auth
# --------------------------------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        admin = Admin.query.filter_by(username=username).first()

        if admin and admin.check_password(password):
            login_user(admin)
            return redirect(url_for("dashboard"))

        flash("That username and password don't match our records.", "error")

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


# --------------------------------------------------------------------------
# Dashboard
# --------------------------------------------------------------------------

@app.route("/")
@login_required
def dashboard():
    total_books = db.session.query(db.func.sum(Book.total_copies)).scalar() or 0
    available_books = db.session.query(db.func.sum(Book.available_copies)).scalar() or 0
    issued_count = total_books - available_books
    member_count = Member.query.count()

    active_loans = Transaction.query.filter_by(return_date=None).all()
    overdue_loans = [t for t in active_loans if t.is_overdue]

    recent_transactions = (
        Transaction.query.order_by(Transaction.issue_date.desc()).limit(6).all()
    )

    return render_template(
        "dashboard.html",
        total_books=total_books,
        available_books=available_books,
        issued_count=issued_count,
        member_count=member_count,
        overdue_count=len(overdue_loans),
        overdue_loans=overdue_loans[:5],
        recent_transactions=recent_transactions,
    )


# --------------------------------------------------------------------------
# Books
# --------------------------------------------------------------------------

@app.route("/books")
@login_required
def books():
    query = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()

    books_query = Book.query
    if query:
        like = f"%{query}%"
        books_query = books_query.filter(
            db.or_(Book.title.ilike(like), Book.author.ilike(like), Book.call_number.ilike(like))
        )
    if category:
        books_query = books_query.filter_by(category=category)

    all_books = books_query.order_by(Book.title).all()
    categories = [c[0] for c in db.session.query(Book.category).distinct().order_by(Book.category)]

    return render_template(
        "books.html", books=all_books, categories=categories, query=query, active_category=category
    )


@app.route("/books/new", methods=["GET", "POST"])
@login_required
def book_new():
    if request.method == "POST":
        try:
            copies = int(request.form.get("total_copies", 1))
        except ValueError:
            copies = 1

        book = Book(
            call_number=request.form["call_number"].strip(),
            title=request.form["title"].strip(),
            author=request.form["author"].strip(),
            isbn=request.form.get("isbn", "").strip(),
            category=request.form["category"].strip() or "General",
            total_copies=copies,
            available_copies=copies,
        )
        db.session.add(book)
        db.session.commit()
        flash(f'"{book.title}" was added to the catalog.', "success")
        return redirect(url_for("books"))

    return render_template("book_form.html", book=None)


@app.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
@login_required
def book_edit(book_id):
    book = db.get_or_404(Book, book_id)

    if request.method == "POST":
        new_total = int(request.form.get("total_copies", book.total_copies))
        copies_on_loan = book.total_copies - book.available_copies
        book.call_number = request.form["call_number"].strip()
        book.title = request.form["title"].strip()
        book.author = request.form["author"].strip()
        book.isbn = request.form.get("isbn", "").strip()
        book.category = request.form["category"].strip() or "General"
        book.total_copies = max(new_total, copies_on_loan)
        book.available_copies = book.total_copies - copies_on_loan

        db.session.commit()
        flash(f'"{book.title}" was updated.', "success")
        return redirect(url_for("books"))

    return render_template("book_form.html", book=book)


@app.route("/books/<int:book_id>/delete", methods=["POST"])
@login_required
def book_delete(book_id):
    book = db.get_or_404(Book, book_id)
    if book.available_copies < book.total_copies:
        flash(f'"{book.title}" still has copies on loan and cannot be removed.', "error")
        return redirect(url_for("books"))
    if book.transactions:
        flash(f'"{book.title}" has loan history on record and cannot be removed, to keep past records intact.', "error")
        return redirect(url_for("books"))

    db.session.delete(book)
    db.session.commit()
    flash(f'"{book.title}" was removed from the catalog.', "success")
    return redirect(url_for("books"))


# --------------------------------------------------------------------------
# Members
# --------------------------------------------------------------------------

@app.route("/members")
@login_required
def members():
    query = request.args.get("q", "").strip()
    members_query = Member.query
    if query:
        like = f"%{query}%"
        members_query = members_query.filter(
            db.or_(Member.name.ilike(like), Member.roll_no.ilike(like))
        )
    all_members = members_query.order_by(Member.name).all()
    return render_template("members.html", members=all_members, query=query)


@app.route("/members/new", methods=["GET", "POST"])
@login_required
def member_new():
    if request.method == "POST":
        member = Member(
            name=request.form["name"].strip(),
            roll_no=request.form["roll_no"].strip(),
            branch=request.form.get("branch", "").strip(),
            email=request.form.get("email", "").strip(),
            phone=request.form.get("phone", "").strip(),
        )
        db.session.add(member)
        db.session.commit()
        flash(f"{member.name} was enrolled as a library member.", "success")
        return redirect(url_for("members"))

    return render_template("member_form.html", member=None)


@app.route("/members/<int:member_id>/edit", methods=["GET", "POST"])
@login_required
def member_edit(member_id):
    member = db.get_or_404(Member, member_id)
    if request.method == "POST":
        member.name = request.form["name"].strip()
        member.roll_no = request.form["roll_no"].strip()
        member.branch = request.form.get("branch", "").strip()
        member.email = request.form.get("email", "").strip()
        member.phone = request.form.get("phone", "").strip()
        db.session.commit()
        flash(f"{member.name}'s record was updated.", "success")
        return redirect(url_for("members"))

    return render_template("member_form.html", member=member)


@app.route("/members/<int:member_id>/delete", methods=["POST"])
@login_required
def member_delete(member_id):
    member = db.get_or_404(Member, member_id)
    if member.active_loans:
        flash(f"{member.name} still has books checked out and cannot be removed.", "error")
        return redirect(url_for("members"))
    if member.transactions:
        flash(f"{member.name} has loan history on record and cannot be removed, to keep past records intact.", "error")
        return redirect(url_for("members"))

    db.session.delete(member)
    db.session.commit()
    flash(f"{member.name} was removed from the member list.", "success")
    return redirect(url_for("members"))


# --------------------------------------------------------------------------
# Circulation: issue / return
# --------------------------------------------------------------------------

@app.route("/issue", methods=["GET", "POST"])
@login_required
def issue():
    if request.method == "POST":
        book = db.get_or_404(Book, int(request.form["book_id"]))
        member = db.get_or_404(Member, int(request.form["member_id"]))

        if book.available_copies < 1:
            flash(f'No copies of "{book.title}" are available right now.', "error")
            return redirect(url_for("issue"))

        transaction = Transaction(
            book_id=book.id,
            member_id=member.id,
            issue_date=date.today(),
            due_date=Transaction.new_due_date(),
        )
        book.available_copies -= 1
        db.session.add(transaction)
        db.session.commit()
        flash(f'"{book.title}" issued to {member.name}, due back {transaction.due_date:%d %b %Y}.', "success")
        return redirect(url_for("transactions"))

    available_books = Book.query.filter(Book.available_copies > 0).order_by(Book.title).all()
    all_members = Member.query.order_by(Member.name).all()
    return render_template("issue.html", available_books=available_books, members=all_members)


@app.route("/transactions")
@login_required
def transactions():
    status = request.args.get("status", "active")
    query = Transaction.query
    if status == "active":
        query = query.filter_by(return_date=None)
    elif status == "returned":
        query = query.filter(Transaction.return_date.isnot(None))

    all_transactions = query.order_by(Transaction.issue_date.desc()).all()
    return render_template("transactions.html", transactions=all_transactions, status=status, fine_per_day=FINE_PER_DAY)


@app.route("/return/<int:transaction_id>", methods=["POST"])
@login_required
def return_book(transaction_id):
    transaction = db.get_or_404(Transaction, transaction_id)
    if transaction.is_returned:
        flash("This copy was already checked back in.", "error")
        return redirect(url_for("transactions"))

    transaction.return_date = date.today()
    transaction.fine_paid = transaction.days_overdue * FINE_PER_DAY if transaction.is_overdue else 0
    transaction.book.available_copies += 1
    db.session.commit()

    if transaction.fine_paid:
        flash(f'"{transaction.book.title}" checked in. Collect a fine of \u20b9{transaction.fine_paid}.', "warning")
    else:
        flash(f'"{transaction.book.title}" checked in on time.', "success")

    return redirect(url_for("transactions"))


@app.route("/about")
@login_required
def about():
    return render_template("about.html")


if __name__ == "__main__":
    app.run(debug=True)

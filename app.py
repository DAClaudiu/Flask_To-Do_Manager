from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import json, os

# Flask app and database setup
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///todo.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

# Theme definitions
THEMES = {
    "dark": {
        "bg": "#030712",          # gray-950
        "surface": "#111827",     # gray-900
        "surface2": "#0b1220",
        "border": "rgba(255,255,255,0.10)",
        "text": "#ffffff",
        "muted": "rgba(255,255,255,0.65)",
        "accent": "#4f46e5",      # indigo-600
        "accentHover": "#6366f1", # indigo-500
        "dangerHover": "rgba(220,38,38,0.80)",
    },
    "light": {
        "bg": "#f8fafc",          # slate-50
        "surface": "#ffffff",
        "surface2": "#f1f5f9",
        "border": "rgba(2,6,23,0.12)",
        "text": "#0f172a",        # slate-900
        "muted": "rgba(15,23,42,0.70)",
        "accent": "#2563eb",      # blue-600
        "accentHover": "#1d4ed8", # blue-700
        "dangerHover": "#dc2626",
    },
    "sunset": {
        "bg": "#120a0a",
        "surface": "#1f1112",
        "surface2": "#140b0c",
        "border": "rgba(255,255,255,0.10)",
        "text": "#fff7ed",
        "muted": "rgba(255,247,237,0.70)",
        "accent": "#f97316",      # orange-500
        "accentHover": "#fb923c", # orange-400
        "dangerHover": "rgba(220,38,38,0.85)",
    },
    "emerald": {
        "bg": "#04130c",
        "surface": "#0b1f15",
        "surface2": "#06160f",
        "border": "rgba(255,255,255,0.10)",
        "text": "#ecfdf5",
        "muted": "rgba(236,253,245,0.70)",
        "accent": "#10b981",      # emerald-500
        "accentHover": "#34d399", # emerald-400
        "dangerHover": "rgba(220,38,38,0.85)",
    },
}

# Database models
class TodoList(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)

    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

    items = db.relationship(
        "TodoItem",
        backref="list",
        cascade="all, delete-orphan",
        lazy=True
    )

# Helper functions and decorators
# Get the currently logged-in user
def current_user():
    user_id = session.get("user_id")
    if user_id:
        return User.query.get(user_id)
    return None

# Decorator to require login for certain routes
def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not current_user():
            flash("Please log in to continue.", "error")
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)
    return wrapped

# Todo item model
class TodoItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.String(200), nullable=False)
    completed = db.Column(db.Boolean, nullable=False, default=False)
    position = db.Column(db.Integer, nullable=False, default=0)

    list_id = db.Column(db.Integer, db.ForeignKey("todo_list.id"), nullable=False)

# User model
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    theme = db.Column(db.String(20), nullable=False, default="dark")

    lists = db.relationship(
        "TodoList",
        backref="owner",
        cascade="all, delete-orphan",
        lazy=True
    )

# Context processor to inject global variables into templates
@app.context_processor
def inject_globals():
    user = current_user()
    theme_name = user.theme if user else "dark"
    return {
        "current_user": user,
        "themes": THEMES.keys(),
        "theme_name": theme_name,
        "theme": THEMES[theme_name],
    }


# Routes
# Home page showing user's todo lists
@app.route("/")
@login_required
def index():
    user = current_user()
    lists = TodoList.query.filter_by(user_id=user.id).all()
    return render_template("index.html", lists=lists)

# User signup route
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        if not username or not password:
            flash("All fields are required.", "error")
            return redirect(request.url)

        if User.query.filter_by(username=username).first():
            flash("Username already exists.", "error")
            return redirect(request.url)

        user = User(
            username=username,
            password_hash=generate_password_hash(password),
            theme="dark"
        )
        db.session.add(user)
        db.session.commit()

        session["user_id"] = user.id
        flash("Account created.", "success")
        return redirect(url_for("index"))

    return render_template("signup.html")

# User login route
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        user = User.query.filter_by(username=username).first()
        if not user or not check_password_hash(user.password_hash, password):
            flash("Invalid credentials.", "error")
            return redirect(request.url)

        session["user_id"] = user.id
        flash("Logged in successfully.", "success")
        return redirect(url_for("index"))

    return render_template("login.html")
# User logout route
@app.route("/logout", methods=["POST"])
def logout():
    session.pop("user_id", None)
    flash("Logged out.", "success")
    return redirect(url_for("login"))

# Create a new todo list
@app.route("/lists/new", methods=["GET", "POST"])
@login_required
def new_list():
    user = current_user()
    if request.method == "POST":
        name = request.form["name"].strip()

        if not name:
            flash("List name cannot be empty.", "error")
            return redirect(request.url)

        if len(name) > 120:
            flash("List name is too long.", "error")
            return redirect(request.url)

        items_json = request.form.get("items_json", "[]")
        try:
            items = json.loads(items_json)
        except json.JSONDecodeError:
            flash("Invalid items data.", "error")
            return redirect(request.url)

        todo_list = TodoList(name=name, user_id=user.id)

        pos = 0
        for item in items:
            text = (item.get("text") or "").strip()
            if not text:
                continue
            completed = bool(item.get("completed"))
            todo_list.items.append(
                TodoItem(text=text, completed=completed, position=pos)
            )
            pos += 1

        db.session.add(todo_list)
        db.session.commit()

        flash("List created successfully.", "success")
        return redirect(url_for("index"))

    list_data = {"name": "", "items": []}
    return render_template("list_editor.html", list_data=list_data)


# Edit an existing todo list
@app.route("/lists/<int:list_id>/edit", methods=["GET", "POST"])
@login_required
def edit_list(list_id):
    user = current_user()
    todo_list = TodoList.query.filter_by(
        id=list_id,
        user_id=user.id
    ).first_or_404()

    if request.method == "POST":
        name = request.form["name"].strip()

        
        if not name:
            flash("List name cannot be empty.", "error")
            return redirect(request.url)

        if len(name) > 120:
            flash("List name is too long.", "error")
            return redirect(request.url)

        todo_list.name = name
        todo_list.items.clear()
        items_json = request.form.get("items_json", "[]")
        try:
            items = json.loads(items_json)
        except json.JSONDecodeError:
            flash("Invalid items data.", "error")
            return redirect(request.url)
        pos = 0
        for item in items:
            text = (item.get("text") or "").strip()
            if not text:
                continue
            completed = bool(item.get("completed"))
            todo_list.items.append(TodoItem(text=text, completed=completed, position=pos))
            pos += 1
        db.session.commit()

        flash("List updated successfully.", "success")
        return redirect(url_for("index"))


    items_sorted = sorted(todo_list.items, key=lambda x: x.position)

    list_data = {
        "name": todo_list.name,
        "items": [
            {"text": item.text, "completed": item.completed}
            for item in items_sorted
        ]
    }
    return render_template("list_editor.html", list_data=list_data)


# Delete a todo list
@app.route("/lists/<int:list_id>/delete", methods=["POST"])
@login_required
def delete_list(list_id):
    user = current_user()
    todo_list = TodoList.query.filter_by(
        id=list_id,
        user_id=user.id
    ).first_or_404()
    db.session.delete(todo_list)
    db.session.commit()

    flash("List deleted.", "success")
    return redirect(url_for("index"))

# Set user theme
@app.route("/theme", methods=["POST"])
@login_required
def set_theme():
    user = current_user()
    theme = request.form.get("theme", "dark")
    if theme not in THEMES:
        flash("Invalid theme.", "error")
        return redirect(url_for("index"))

    user.theme = theme
    db.session.commit()
    flash(f"Theme set to {theme}.", "success")
    return redirect(request.referrer or url_for("index"))



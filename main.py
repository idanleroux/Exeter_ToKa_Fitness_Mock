################ LIBRARY IMPORT ################

import sqlite3
import os
from email import message
from unittest import result

from flask import (
    Flask,
    g,
    render_template,
    redirect,
    url_for,
    request,
    make_response
)

from werkzeug.security import generate_password_hash, check_password_hash

################ IMPORT .PYs ################

from sessions import (
    init_sessions,
    load_user,
    create_session,
    destroy_session,
    COOKIE_NAME
)

from db_setup import do_both, DATABASE

################ PRE-LAUNCH RUN CODE ################

# Initialise database
do_both()

app = Flask(__name__)

# encryption key ################ CHANGE TO .ENV ################
app.secret_key = "YOUR_LONG_RANDOM_SECRET_KEY"

# Initialise server-side sessions table
init_sessions()

################ FUNCTIONS SECTION ################

# Login / signup functions

def check_email(user_email, user_password):

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    user = conn.execute("""
        SELECT user_id, password
        FROM users
        WHERE email = ?
    """, (user_email,)).fetchone()

    conn.close()

    if user is None:
        return None

    if check_password_hash(user["password"], user_password):
        return user["user_id"]

    return None


def signup_func(user_email, hashed_user_password):

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    c_email = conn.execute("""
        SELECT user_id FROM users WHERE email = ?
    """, (user_email,)).fetchone()

    if c_email is not None:
        conn.close()
        return None

    conn.execute("""
        INSERT INTO users (email, password, account_type)
        VALUES (?, ?, ?)
    """, (user_email, hashed_user_password, "free"))

    new_id = conn.execute("""
        SELECT user_id FROM users WHERE email = ?
    """, (user_email,)).fetchone()["user_id"]

    conn.commit()
    conn.close()

    return new_id


# Booking / sessions functions
def add_booking(i_time, i_location, i_activity):
    i_user_id = g.user["user_id"]
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    conn.execute(
        """
        INSERT INTO pt_sessions (user_id, time, location, activity)
        VALUES (?, ?, ?, ?)
        """,
        (i_user_id, i_time, i_location, i_activity)
    )

    conn.commit()
    conn.close()

    return "Added your booking successfully"

def get_bookings():
    current_user_id = g.user["user_id"]
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    bookings = conn.execute(
        "SELECT * FROM pt_sessions WHERE user_id = ?",
        (current_user_id,)
    ).fetchall()

    conn.close()
    return bookings

# Posts / Community functions
def get_all_posts():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    community_posts = conn.execute("SELECT * FROM community_posts")

    return community_posts

def make_new_post(title, description):
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    conn.execute("""
                 INSERT INTO community_posts (post_title, post_description)
                 VALUES (?, ?)
                 """,
                 (title, description))
    conn.commit()
    conn.close()

# Meal plan function
def get_meal_plan(calorie, protein, diet):
    if calorie == "high":
        if protein == "high":
            if diet == "vegan":
                return "HHv"
            if diet == "vegetarian":
                return "HHV"
            if diet == "omnivore":
                return "HHO"
            return "HHP"
        if diet == "vegan":
            return "HRv"
        if diet == "vegetarian":
            return "HRV"
        if diet == "omnivore":
            return "HRO"
        return "HRP"
    if protein == "high":
        if diet == "vegan":
            return "LHv"
        if diet == "vegetarian":
            return "LHV"
        if diet == "omnivore":
            return "LHO"
        return "LHP"
    if diet == "vegan":
        return "LRv"
    if diet == "vegetarian":
        return "LRV"
    if diet == "omnivore":
        return "LRO"
    return "LRP"

def get_meals(code):
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    row = conn.execute("""
        SELECT meals
        FROM diet
        WHERE code = ?
    """, (code,)).fetchone()

    conn.close()
    return row["meals"] if row else None

################ FLASK SECTION ################

# Load current user on every request
@app.before_request
def before_request():
    load_user()

# Prevent browsers caching logged-in pages
@app.after_request
def prevent_cache(response):

    if getattr(g, "user", None) is not None:

        response.headers["Cache-Control"] = (
            "no-store, no-cache, must-revalidate, private"
        )

        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"

    return response

################ FREE ACCESS PAGES ################

# Homepage
@app.route("/")
def index():
    return render_template("index.html")

# Signup
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if g.user is not None:
        print("#################### ALREADY LOGGED IN ####################")
        return redirect(url_for("index"))

    if request.method == "POST":
        hashed_password = generate_password_hash(request.form["password"])
        user_id = signup_func(
            request.form["email"],
            hashed_password
        )
        if user_id is not None:
            print("#################### SIGNUP SUCCESSFUL ####################")
            return create_session(user_id)
        print("#################### SIGNUP FAILED ####################")
        return render_template("signup.html")
    return render_template("signup.html")

# Login


@app.route("/login", methods=["GET", "POST"])
def login():

    if g.user is not None:
        print("#################### ALREADY LOGGED IN ####################")
        return redirect(url_for("logout"))

    if request.method == "POST":

        user_id = check_email(
            request.form["email"],
            request.form["password"]
        )

        if user_id is not None:
            print("#################### LOGIN SUCCESSFUL ####################")
            return create_session(user_id)

        print("#################### LOGIN FAILED ####################")
        return render_template("login.html")

    return render_template("login.html")

# Advice
@app.route("/advice")
def advice():
    return render_template("advice.html")

################ LOGGED IN PAGES ################

# Logout
@app.route("/logout", methods=["GET", "POST"])
def logout():
    if g.user is None:
        print("#################### NOT LOGGED IN ####################")
        return redirect(url_for("login"))

    if request.method == "POST":
        destroy_session()

        response = make_response(
            redirect(url_for("login"))
        )
        response.delete_cookie(
            COOKIE_NAME,
            path="/"
        )
        return response
    return render_template("L_logout.html")

# Workouts Page
@app.route("/workouts")
def workouts():
    if g.user is None:
        print("#################### NOT LOGGED IN ####################")
        return redirect(url_for("login"))

    return render_template("L_workouts.html")

# Diets
@app.route("/diets", methods=["GET", "POST"])
def diets():

    if g.user is None:
        print("#################### NOT LOGGED IN ####################")
        return redirect(url_for("login"))

    meal_plan = None
    if request.method == "POST":
        calorie = request.form.get("calorie")
        protein = request.form.get("protein")
        diet_type = request.form.get("diet")
        if not all([calorie, protein, diet_type]):
            results = "You need to select 3, one protein, one calorie and on food type"
            return render_template("L_diets.html", results=results)
        code = get_meal_plan(calorie, protein, diet_type)
        results = get_meals(code)
        return render_template("L_diets.html", results=results)

    return render_template("L_diets.html")

################ OTHER TYPE PAGES ################

# Navbar
@app.route("/navbar")
def navbar():
    return render_template("navbar.html")

# Premium required error
@app.route("/premium-required")
def premium_required():
    if g.user is None:
        print("#################### NOT LOGGED IN ####################")
        return redirect(url_for("login"))
    return render_template("premium_required.html")


################ PREMIUM PAGES ################

# Premium PT sessions
@app.route("/sessions", methods=["GET", "POST"])
def sessions():
    if g.user is None:
        print("#################### NOT LOGGED IN ####################")
        return redirect(url_for("login"))

    if g.user["account_type"] != "premium":
        print("#################### NOT PREMIUM ####################")
        return redirect(url_for("premium_required"))

    s_message = "Enter details for your booking"

    if request.method == "POST":
        i_time = request.form.get("time")
        i_location = request.form.get("location")
        i_activity = request.form.get("activity")

        if not all([i_time, i_location, i_activity]):
            s_message = "You need to select time, location, activity"
        else:
            s_message = add_booking(i_time, i_location, i_activity)

    bookings = get_bookings()
    return render_template("P_pt_sessions.html", s_message=s_message, bookings=bookings)

# Community
@app.route("/community", methods=["GET", "POST"])
def community():
    r_result = "Make a new post : )"

    if g.user is None:
        print("#################### NOT LOGGED IN ####################")
        return redirect(url_for("login"))

    if g.user["account_type"] != "premium":
        print("#################### NOT PREMIUM ####################")
        return redirect(url_for("premium_required"))

    if request.method == "POST":
        title = request.form.get("title")
        description = request.form.get("description")

        if not all([title, description]):
            r_result = "You need to add a title and a description"
        else:
            make_new_post(title, description)
            r_result = "Post created"

    published_posts = get_all_posts()
    return render_template("P_community.html", published_posts=published_posts, r_result=r_result)

################ LOAD SITE ################

if __name__ == "__main__":
    app.run(debug=True)
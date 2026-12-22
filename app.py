# Erie Bike Cooperative Logging System
# This program records visitor and volunteer information.
# Volunteers have their time and volunteer reason collected to assist with obtaining grants and such.

# Hours of visitors are not recorded.

# Web pages have a set structure. Pieces can be omitted where unnecessary. It is detailed below:
# CHECKS - any action or verification that may need to happen prior to loading data
# FORM - creation of the form object and any data manipulation
# DATA - any data strictly necessary for both the POST and GET routes
# POST - handling of a form submission
# GET - serving the initial page


# ------------------ imports -------------------------------------------------------------------------------------------


import fcntl
import socket
import struct

from datetime import datetime
from wtforms.validators import Optional
from werkzeug.security import check_password_hash
from werkzeug.middleware.proxy_fix import ProxyFix
from flask import Flask, render_template, redirect, url_for, flash, request, jsonify
from flask_login import LoginManager, login_user, login_required, logout_user, current_user

from user import User
from config import DEBUG_HOST, DEBUG_PORT, DATE_FORMAT, DATETIME_FORMAT, FLASK_SECRET_KEY
from database import get_db, get_db_readonly, get_saved_volunteers, get_visitors, get_sign_out_list, get_volunteers, get_dates_with_logs, get_db_tables
from forms import VisitorForm, VolunteerSignInForm, AdminLogInForm, VolunteerSignOutForm, VolunteerAddForm, MultiDateSelectForm, SingleDateSelectForm, DataEditForm, OffsiteDataForm


# ------------------ flask config --------------------------------------------------------------------------------------


# flask app instance
app = Flask(__name__)

# allow nginx proxy to forward data correctly
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=0, x_port=0, x_prefix=0)

# configure secret key for forms
app.config["SECRET_KEY"] = FLASK_SECRET_KEY

# not doing anything at the moment
login_manager = LoginManager(app)

# page to log in
login_manager.login_view = "admin"

# custom login manager error
login_manager.login_message = "Please log in."
login_manager.login_message_category = "error"


# ------------------ user routes ---------------------------------------------------------------------------------------


# home page to select visitor or volunteer with admin panel link in top right corner
@app.get("/")
def greeter():
    # CHECKS
    if current_user.is_authenticated:
        logout_user()

    # GET
    return render_template("greeter.html")


# visitor form with no hour tracking
@app.route("/visitor/form", methods=["GET", "POST"])
def visitor_form():
    # FORM
    form = VisitorForm()

    # POST
    if form.validate_on_submit():
        # get submission timestamp
        now = datetime.now()
        timestamp = now.strftime(DATETIME_FORMAT)

        # insert the new data into the database and insert None for empty strings
        with get_db() as (con, cur):
            statement = f"""
                INSERT INTO visitor_log (datetime, name, reason, email, note)
                VALUES (?, ?, ?, ?, ?)
            """
            parameters = (
                timestamp,
                form.name.data.strip(),
                form.reason.data,
                form.email.data.strip() if form.email.data.strip() else None,
                form.note.data.strip() if form.note.data.strip() else None
            )
            cur.execute(statement, parameters)

        # show success notice on main page
        flash(message=f"Thanks for visiting, {form.name.data}!")
        return redirect(url_for("greeter"))

    # GET
    return render_template("visitor_form.html", form=form)


# volunteer sign in/out select page
@app.get("/volunteer/options")
def volunteer_options():
    # GET
    return render_template("volunteer_options.html")


# volunteer form with hour tracking
@app.route("/volunteer/form", methods=["GET", "POST"])
def volunteer_form():
    # FORM
    form = VolunteerSignInForm()

    # DATA
    volunteers = get_saved_volunteers()

    volunteer_numbers = [volunteer["volunteer_number"] for volunteer in volunteers]
    names = [volunteer["name"] for volunteer in volunteers]

    volunteer_pairs = []

    if len(volunteer_numbers) == 0:
        volunteer_pairs.append("No saved volunteers.")

    for i in range(len(volunteer_numbers)):
        # index 0 has numbers, index 1 has names
        try:
            # try to slice out name with last initial: Johnny A
            space = names[i].index(" ")
            abbr_name = names[i][:space + 2]

            volunteer_pairs.append(f"{volunteer_numbers[i]} - {abbr_name}")
        except ValueError:
            volunteer_pairs.append(f"{volunteer_numbers[i]} - {names[i]}")

    # POST
    if request.method == "POST":
        # don't validate reason if unnecessary
        if request.method == "POST" and request.form.get("number", "").strip():
            form.reason.validators = [Optional()]
            form.safety.validators = [Optional()]
            form.liability.validators = [Optional()]

    if form.validate_on_submit():
        # get submission timestamp
        now = datetime.now()
        timestamp = now.strftime(DATETIME_FORMAT)

        # check if the user is a regular volunteer
        if form.number.data:
            if form.number.data not in volunteer_numbers:
                # turn volunteer number field red
                form.name.render_kw = {"autofocus": False}
                form.number.render_kw = {"autofocus": True}

                flash("Invalid volunteer number, please ask to be given a number if you volunteer frequently.")
                return render_template("volunteer_form.html", form=form, volunteer_pairs=sorted(volunteer_pairs))
            # valid volunteer number
            else:
                with get_db() as (con, cur):
                    query = f"SELECT name, reason, email FROM volunteers WHERE volunteer_number = ?"
                    cur.execute(query, [form.number.data])
                    data = cur.fetchone()

                    # duplicate prevention
                    volunteers = get_volunteers()

                    today_names = list(reversed([volunteer["name"] for volunteer in volunteers]))
                    today_hours = list(reversed([volunteer["hours"] for volunteer in volunteers]))

                    if data["name"] in today_names:
                        index = today_names.index(data["name"])
                        if today_hours[index] == 0:
                            flash(f"You are already signed in, {data["name"]}.")
                            return render_template("volunteer_form.html", form=form, volunteer_pairs=sorted(volunteer_pairs))

                    statement = f"INSERT INTO volunteer_log (datetime, name, reason, email, hours) VALUES (?, ?, ?, ?, ?)"
                    parameters = (timestamp, data["name"], data["reason"], data["email"], 0.0)
                    cur.execute(statement, parameters)

                    flash(f"Welcome, {data['name']}! Remember to sign out before leaving.")
                    return redirect(url_for("greeter"))
        # normal form submission
        if not (form.name.data or "").strip():
            # just whitespace for name
            form.name.render_kw = {"autofocus": False}

            flash("Please enter your name and select a reason for volunteering.")
            return render_template("volunteer_form.html", form=form, volunteer_pairs=sorted(volunteer_pairs))

        # duplicate prevention
        volunteers = get_volunteers()

        today_names = list(reversed([volunteer["name"] for volunteer in volunteers]))
        today_hours = list(reversed([volunteer["hours"] for volunteer in volunteers]))

        if form.name.data in today_names:
            index = today_names.index(form.name.data)
            if today_hours[index] == 0:
                flash(f"You are already signed in, {form.name.data}.")
                return render_template("volunteer_form.html", form=form, volunteer_pairs=sorted(volunteer_pairs))

        # good submission
        with get_db() as (con, cur):
            statement = f"INSERT INTO volunteer_log (datetime, name, reason, email, note, hours) VALUES (?, ?, ?, ?, ?, ?)"
            parameters = (
                timestamp,
                form.name.data.strip(),
                form.reason.data,
                form.email.data.strip() if form.email.data.strip() else None,
                form.note.data.strip() if form.note.data.strip() else None,
                0.0
            )
            cur.execute(statement, parameters)

            flash(f"Hi, {form.name.data}! Remember to sign out before leaving.")
            return redirect(url_for("greeter"))

    # GET
    return render_template("volunteer_form.html", form=form, volunteer_pairs=sorted(volunteer_pairs))


# volunteer sign out page
@app.route("/volunteer/sign_out", methods=["GET", "POST"])
def volunteer_sign_out():
    # FORM
    form = VolunteerSignOutForm()

    # DATA
    volunteers = get_sign_out_list()
    if len(volunteers) == 0:
        flash("There is no one to sign out.")
        return redirect(url_for("volunteer_options"))
    form.names.choices = [(person["name"], person["name"]) for person in volunteers]

    # POST
    if form.validate_on_submit():
        selected_names = form.names.data

        if len(selected_names) == 0:
            flash("No one was signed out.")
            return redirect(url_for("greeter"))

        with get_db() as (con, cur):
            for person in volunteers:
                if person["name"] in selected_names:
                    statement = "UPDATE volunteer_log SET hours = ? WHERE id = ?"
                    parameters = (round(person["hours"] + 0.01, 2), person["id"])
                    cur.execute(statement, parameters)

        names_string = ", ".join(selected_names)
        flash(f"{names_string} {"has" if len(selected_names) == 1 else "have"} been signed out.")
        return redirect(url_for("greeter"))

    # GET
    return render_template("volunteer_sign_out.html", form=form, volunteers=volunteers)


# ------------------ admin routes --------------------------------------------------------------------------------------


# admin sign in page
@app.route("/admin", methods=["GET", "POST"])
def admin():
    # FORM
    form = AdminLogInForm()

    # POST
    if form.validate_on_submit():
        with get_db_readonly() as (con, cur):
            cur.execute("SELECT password FROM users WHERE id = 1")
            row = cur.fetchone()

            if check_password_hash(pwhash=row["password"], password=form.password.data):
                user = load_user()
                login_user(user)
                return redirect(url_for("admin_panel"))
            else:
                return render_template("admin.html", form=form)

    # GET
    return render_template("admin.html", form=form)


# admin panel
@app.get("/admin/panel")
@login_required
def admin_panel():
    # GET
    return render_template("admin_panel.html")


# daily recap of data   -- please fix this shit my god
@app.get("/admin/daily_recap")
@login_required
def daily_recap():
    # DATA
    visitors = get_visitors()
    num_visitors = len(visitors)
    num_repairs = 0

    for person in visitors:
        if person["reason"] == "Repair":
            num_repairs += 1

    volunteers = get_volunteers()
    num_volunteers = len(volunteers)
    volunteer_hours = 0
    remaining = 0

    for person in volunteers:
        volunteer_hours += person["hours"]
        if person["hours"] == 0:
            remaining += 1

    data = {
        "Visitors today": num_visitors,
        "Visitor repairs": num_repairs,
        "Volunteers today": num_volunteers,
        "Volunteer hours": round(volunteer_hours, 2)
    }

    # GET
    return render_template("daily_recap.html", data=data, remaining=remaining)


# view old data
@app.route("/admin/data/view", methods=["GET", "POST"])
@login_required
def view_data():
    # FORM
    form = MultiDateSelectForm()
    dates = get_dates_with_logs()
    form.dates.choices = [(date, date) for date in dates]

    # POST
    if form.validate_on_submit():
        # overwrite dates if we don't want all
        if form.selected.data:
            dates = form.dates.data

        data = []

        for date in dates:
            visitors = get_visitors([date])
            num_visitors = len(visitors)
            num_repairs = 0

            for person in visitors:
                if person["reason"] == "Repair":
                    num_repairs += 1

            volunteers = get_volunteers([date])
            num_volunteers = len(volunteers)
            volunteer_hours = 0

            for person in volunteers:
                volunteer_hours += person["hours"]

            data.append({
                "Date": date,
                "Visitors": num_visitors,
                "Visitor repairs": num_repairs,
                "Volunteers": num_volunteers,
                "Volunteer hours": round(volunteer_hours, 2)
            })

        return render_template("view_data.html", data=data)

    # GET
    return render_template("date_select.html", form=form)


# select day to edit data
@app.route("/admin/data/select", methods=["GET", "POST"])
@login_required
def select_edit_data():
    # FORM
    form = SingleDateSelectForm()
    dates = get_dates_with_logs()
    form.date.choices = [(date, date) for date in dates]

    # POST
    if form.validate_on_submit():
        # invalid form
        if form.date.data is None or form.date.data == "" or form.date.data not in dates:
            flash("Please select a date from the list.")
            return render_template("select_edit_data.html", form=form)
        # valid submission
        return redirect(url_for("edit_data", date=form.date.data))

    # GET
    return render_template("select_edit_data.html", form=form)


# data edit
@app.route("/admin/data/edit", methods=["GET", "POST"])
@login_required
def edit_data():
    # FORM
    date = request.args.get("date", f"{datetime.now().strftime('%Y-%m-%d')}")
    volunteers = get_volunteers([date])

    for volunteer in volunteers:
        volunteer.pop("reason", None)
        volunteer.pop("email", None)
        volunteer.pop("note", None)
        volunteer["arrival_time"] = datetime.strptime(volunteer.pop("datetime"), DATETIME_FORMAT).time() # type: ignore

        volunteer["duration"] = volunteer.pop("hours")

    form = DataEditForm(data={"items": volunteers})

    # POST
    if form.validate_on_submit():
        # data comes in dict like {"items": [{}, {}, {}]}
        data = form.data["items"]
        date_obj = datetime.strptime(date, DATE_FORMAT).date()

        with get_db() as (con, cur):
            for change in data:
                combo = datetime.combine(date_obj, change["arrival_time"])
                combo_string = combo.strftime(DATETIME_FORMAT)

                statement = """
                    UPDATE volunteer_log
                    SET datetime = ?, hours = ?
                    WHERE id = ?"""
                parameters = [combo_string, change["duration"], change["id"]]
                cur.execute(statement, parameters)

        flash("Changes saved.")
        return redirect(url_for("admin_panel"))

    # GET
    return render_template("edit_data.html", form=form, date=date)


# add regular volunteer form
@app.route("/admin/volunteer/add", methods=["GET", "POST"])
@login_required
def volunteer_add():
    # FORM
    form = VolunteerAddForm()

    # DATA
    volunteers = get_saved_volunteers()

    volunteer_numbers = [volunteer["volunteer_number"] for volunteer in volunteers]
    names = [volunteer["name"] for volunteer in volunteers]

    volunteer_pairs = []

    if len(volunteer_numbers) == 0:
        volunteer_pairs.append("No saved volunteers.")

    for i in range(len(volunteer_numbers)):
        # index 0 has numbers, index 1 has names
        try:
            # try to slice out name with last initial: Johnny A
            space = names[i].index(" ")
            abbr_name = names[i][:space + 2]

            volunteer_pairs.append(f"{volunteer_numbers[i]} - {abbr_name}")
        except ValueError:
            volunteer_pairs.append(f"{volunteer_numbers[i]} - {names[i]}")

    # POST
    if form.validate_on_submit():
        if form.number.data in volunteer_numbers:
            flash("Someone is already using that number, pick another one.")
            return render_template("volunteer_add.html", form=form, volunteer_pairs=sorted(volunteer_pairs))

        if form.name.data in names:
            flash(f"{form.name.data}, you already have a number.")
            return render_template("volunteer_add.html", form=form, volunteer_pairs=sorted(volunteer_pairs))

        with get_db() as (con, cur):
            statement = f"INSERT INTO volunteers (volunteer_number, name, reason, email, phone, note) VALUES (?, ?, ?, ?, ?, ?)"
            parameters = (
                form.number.data,
                form.name.data.strip(),
                form.reason.data,
                form.email.data.strip() if form.email.data.strip() else None,
                form.phone.data.strip() if form.phone.data.strip() else None,
                form.note.data.strip() if form.note.data.strip() else None
            )
            cur.execute(statement, parameters)
            flash(f"Volunteer number {form.number.data} has been assigned to {form.name.data}.")
            return redirect(url_for("admin_panel"))

    # GET
    return render_template("volunteer_add.html", form=form, volunteer_pairs=sorted(volunteer_pairs))


# log offsite data
@app.route("/admin/offsite", methods=["GET", "POST"])
@login_required
def offsite():
    # FORM
    form = OffsiteDataForm()

    # POST
    if form.validate_on_submit():
        # create a table for the offsite data if not present
        if "offsite_log" not in get_db_tables():
            with get_db() as (con, cur):
                offsite_log_statement = f"""
                    CREATE TABLE offsite_log (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        date TEXT NOT NULL,
                        location TEXT NOT NULL,
                        hours REAL NOT NULL,
                        bikes INTEGER NOT NULL,
                        services INTEGER NOT NULL,
                        note TEXT
                    );
                """
                cur.execute(offsite_log_statement)

        # save data to database
        with get_db() as (con, cur):
            statement = f"""
                INSERT INTO offsite_log (date, location, hours, bikes, services, note)
                VALUES (?, ?, ?, ?, ?, ?)
            """
            parameters = (
                form.date.data.strftime(DATE_FORMAT),
                form.location.data.strip(),
                form.hours.data,
                form.bikes.data,
                form.services.data,
                form.note.data.strip() if form.note.data.strip() else None
            )
            cur.execute(statement, parameters)

        # show success notice on main page
        flash(message=f"Data saved successfully.")
        return redirect(url_for("admin_panel"))

    # GET
    form.date.data = datetime.today()
    return render_template("offsite.html", form=form)


# ------------------ API routes ---------------------------------------------------------------------------------------- good


# return the local network address of the server
@app.get("/api/addr")
def return_addr():
    # reply with address string from function
    return jsonify({"address": get_local_addr()}), 200


# ------------------ special routes ------------------------------------------------------------------------------------ good


# redirects a request that enters through the tailnet to the home page through the local ip address
@app.get("/special/redirect")
def special_redirect():
   # redirect user to address string from function
   return redirect(f"https://{get_local_addr()}/", code=302)


# ------------------ helper functions ---------------------------------------------------------------------------------- good


# admin data loader
@login_manager.user_loader
def load_user(user_id: int = 1):
    # pull admin user from database
    with get_db_readonly() as (con, cur):
        cur.execute("SELECT username, password FROM users WHERE id = ?", [user_id])
        user = cur.fetchone()

    return User(user_id=1, username=user["username"], hashed_password=user["password"])


# system call for local ip address
def get_local_addr():
    # debian trixie ethernet default name
    interface = "eno1"

    # create a socket so OS must provide file descriptor
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    # kernel sys call to get network address
    address = socket.inet_ntoa(
        fcntl.ioctl(
            s.fileno(),
            0x8915,
            struct.pack('256s', interface[:15].encode('utf-8')))
        [20:24])

    # clean up socket
    s.close()

    return address


# ------------------ execution guard ----------------------------------------------------------------------------------- good


# debug server when invoked directly
if __name__ == "__main__":
    app.run(host=DEBUG_HOST, port=DEBUG_PORT, debug=True)

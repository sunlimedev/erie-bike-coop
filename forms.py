# Application Web Forms File


# ------------------ imports -------------------------------------------------------------------------------------------


from flask_wtf import FlaskForm
from wtforms import Form, TimeField, FormField, FieldList, FloatField, BooleanField, DateField
from wtforms.widgets.core import CheckboxInput, ListWidget
from wtforms.validators import InputRequired, Optional, NumberRange, Regexp
from wtforms.fields import StringField, EmailField, RadioField, SubmitField, IntegerField, PasswordField, SelectMultipleField, TelField


# ------------------ forms ---------------------------------------------------------------------------------------------


# for visitor_form.html
class VisitorForm(FlaskForm):
    name = StringField(
        label="What is your name?",
        validators=[InputRequired(message="Please enter your name.")],
        render_kw={"autofocus": True}
    )
    reason = RadioField(
        label="What brings you in?",
        validators=[InputRequired(message="Please choose a reason for visiting.")],
        choices=[
            ("Repair", "Repairing a bike"),
            ("Earn-a-Bike", "Earn-a-Bike session"),
            ("Work trade for bike", "Work trade - Bike"),
            ("Info", "Getting info / Just curious"),
            ("Purchase bike or parts", "Purchasing bike or parts"),
            ("Donate bike or parts", "Donating bike or parts"),
            ("Donate money", "Donating money")
        ]
    )
    email = EmailField(
        label="What is your email address?",
        validators=[Optional()],
        render_kw={"placeholder": "optional"}
    )
    note = StringField(
        label="Note",
        validators=[Optional()],
        render_kw={"placeholder": "optional"}
    )
    safety = BooleanField(
        "I am aware of the risks of a communal space with tools available for public use and agree to conduct myself responsibly.",
        validators=[InputRequired(message="Please review the statements at the bottom of the form.")]
    )
    liability = BooleanField(
        "I do not hold the Erie Bike Cooperative or its volunteers responsible for any personal injury in my role as visitor or volunteer on the premises.",
        validators=[InputRequired(message="Please review the statements at the bottom of the form.")]
    )
    submit = SubmitField(
        label="Done"
    )


# for volunteer_form.html
class VolunteerSignInForm(FlaskForm):
    name = StringField(
        label="What is your name?",
        validators=[Optional()],
        render_kw={"autofocus": True}
    )
    number = IntegerField(
        label="Volunteer #",
        validators=[Optional()],
        render_kw={"placeholder": "optional"}
    )
    reason = RadioField(
        label="What brings you in?",
        validators=[InputRequired(message="Please choose a reason for volunteering.")],
        choices=[
            ("Help", "Here to help"),
            ("Center", "I'm from the Center"),
            ("Service", "Service hours"),
            ("Other", "Other")
        ]
    )
    email = EmailField(
        label="What is your email address?",
        validators=[Optional()],
        render_kw={"placeholder": "optional"}
    )
    note = StringField(
        label="Note",
        validators=[Optional()],
        render_kw={"placeholder": "optional"}
    )
    safety = BooleanField(
        "I am aware of the risks of a communal space with tools available for public use and agree to conduct myself responsibly.",
        validators=[InputRequired(message="Please review the statements at the bottom of the form.")]
    )
    liability = BooleanField(
        "I do not hold the Erie Bike Cooperative or its volunteers responsible for any personal injury in my role as visitor or volunteer on the premises.",
        validators=[InputRequired(message="Please review the statements at the bottom of the form.")]
    )
    submit = SubmitField(
        label="Done"
    )


# for volunteer_sign_out.html
class VolunteerSignOutForm(FlaskForm):
    names = SelectMultipleField(
        label="Current Volunteers",
        choices=[],
        option_widget=CheckboxInput(),
        widget=ListWidget(prefix_label=False)  # type: ignore
    )
    submit = SubmitField(
        label="Sign out"
    )


# for admin.html
class AdminLogInForm(FlaskForm):
    password = PasswordField(
        label="Admin Password",
        validators=[InputRequired(message="Please enter your password.")],
        render_kw={"autofocus": True}
    )
    submit = SubmitField(
        label="Log in"
    )


# for volunteer_add.html
class VolunteerAddForm(FlaskForm):
    number = IntegerField(
        label="Choose a three-digit volunteer number:",
        validators=[
            InputRequired(message="Please choose a volunteer number."),
            NumberRange(min=100, max=999)
        ],
    )
    name = StringField(
        label="What is your name?",
        validators=[InputRequired(message="Please enter your name.")],
        render_kw={"autofocus": True}
    )
    reason = RadioField(
        label="What is your reason for volunteering?",
        validators=[InputRequired(message="Please choose a reason for visiting.")],
        choices=[
            ("Help", "Here to help"),
            ("Center", "I'm from the Center"),
            ("Service", "Service hours"),
            ("Other", "Other")
        ]
    )
    email = EmailField(
        label="What is your email address?",
        validators=[Optional()],
        render_kw={"placeholder": "recommended, but optional"}
    )
    phone = TelField(
        label="What is your phone number?",
        validators = [
            Optional(),
            Regexp(
                r"^\+?1?\s*\(?-?\d{3}\)?\s*-?\d{3}\s*-?\d{4}$",
                message="Invalid phone number format. Try (123) 456-7890 or 1234567890."
            )
        ],
        render_kw = {"placeholder": "optional"}
    )
    note = StringField(
        label="Note",
        validators=[Optional()],
        render_kw={"placeholder": "optional"}
    )
    safety = BooleanField(
        "I am aware of the risks of a communal space with tools available for public use and agree to conduct myself responsibly.",
        validators=[InputRequired(message="Please review the statements at the bottom of the form.")]
    )
    liability = BooleanField(
        "I do not hold the Erie Bike Cooperative or its volunteers responsible for any personal injury in my role as visitor or volunteer on the premises.",
        validators=[InputRequired(message="Please review the statements at the bottom of the form.")]
    )
    submit = SubmitField(
        label="Done"
    )


# for date_select.html
class MultiDateSelectForm(FlaskForm):
    dates = SelectMultipleField(
        label="Dates",
        choices=[],
        option_widget=CheckboxInput(),
        widget=ListWidget(prefix_label=False)  # type: ignore
    )
    every = SubmitField(
        label="View all"
    )
    selected = SubmitField(
        label="View selected"
    )


# for select_edit_data.html
class SingleDateSelectForm(FlaskForm):
    date = RadioField(
        label="Dates",
        choices=[],
        validators=[InputRequired(message="Please choose a date.")]
    )
    submit = SubmitField(
        label="Edit selected"
    )


# for edit_data.html
class DataEditSubForm(Form):
    # make hidden in form
    id = IntegerField(
        label="ID"
    )
    name = StringField(
        label="Name"
    )
    arrival_time = TimeField(
        label="Arrival time",
        format="%H:%M",
        validators=[InputRequired(message="Please specify a time for all fields.")],
    )
    duration = FloatField(
        label="Duration (hours)",
        validators=[
            InputRequired(message="Please specify a duration for all fields."),
            NumberRange(min=0, max=24, message="Hours must be between 0.01 and 24.")
        ],
        render_kw={"step": "0.01"}
    )


# for edit_data.html
class DataEditForm(FlaskForm):
    items = FieldList(
        FormField(DataEditSubForm)
    )
    submit = SubmitField(
        label="Save changes"
    )


# for offsite.html
class OffsiteDataForm(FlaskForm):
    date = DateField(
        label="Date",
        format="%Y-%m-%d",
        validators=[InputRequired(message="Please enter a date.")]
    )
    location = StringField(
        label="Location",
        validators=[InputRequired(message="Please enter a location.")],
        render_kw={"placeholder": "ex: Perry Square"}
    )
    hours = FloatField(
        label="Total volunteer hours",
        validators=[
            InputRequired(message="Please enter a value in the 'Hours' field."),
            NumberRange(min=0, message="Hours must be greater than or equal to 0.")
        ],
        render_kw={
            "placeholder": "0.0", "step": "0.1"
        }
    )
    bikes = IntegerField(
        label="Bikes out",
        validators=[
            InputRequired(message="Please enter a value in the 'Bikes' field."),
            NumberRange(min=0, message="Bikes out must be greater than or equal to 0.")
        ],
        render_kw={"placeholder": "0"}
    )
    services = IntegerField(
        label="Services performed",
        validators=[InputRequired(message="Please enter a value in the 'Services' field."),
            NumberRange(min=0, message="Services performed must greater than or equal to 0.")
        ],
        render_kw={"placeholder": "0"}
    )
    note = StringField(
        label="Note",
        validators=[Optional()]
    )
    submit = SubmitField(
        label="Done"
    )
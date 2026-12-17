# Application Database Functions File


# ------------------ imports -------------------------------------------------------------------------------------------


import sqlite3

from pathlib import Path
from datetime import datetime
from contextlib import contextmanager
from werkzeug.security import generate_password_hash

from config import ADMIN_PASSWORD, DATABASE_FILE, DATETIME_FORMAT, DATE_FORMAT


# ------------------ functions -----------------------------------------------------------------------------------------


# provide a database connection to caller in write configuration
@contextmanager
def get_db():
    # create file if necessary with admin user
    if not DATABASE_FILE.is_file():
        create_db(DATABASE_FILE)

    # connect to database and lock file
    con = sqlite3.connect(DATABASE_FILE, isolation_level="IMMEDIATE")
    con.row_factory = sqlite3.Row
    cur = con.cursor()

    # execute pragmas for better concurrency
    pragmas = [
        "PRAGMA synchronous = NORMAL;",
        "PRAGMA busy_timeout = 5000;",
        "PRAGMA cache_size = -20000;"
    ]
    for pragma in pragmas:
        cur.execute(pragma)

    # yield the database connection to the caller and commit changes
    try:
        yield con, cur
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        cur.close()
        con.close()


# provide a database connection to caller in read configuration
@contextmanager
def get_db_readonly():
    # create file if necessary with admin user
    if not DATABASE_FILE.is_file():
        create_db(DATABASE_FILE)

    # connect to database without locking file
    con = sqlite3.connect(DATABASE_FILE, isolation_level="DEFERRED")
    con.row_factory = sqlite3.Row
    cur = con.cursor()

    # execute pragmas for better concurrency
    pragmas = [
        "PRAGMA synchronous = NORMAL;",
        "PRAGMA busy_timeout = 5000;",
        "PRAGMA cache_size = -20000;"
    ]
    for pragma in pragmas:
        cur.execute(pragma)

    # yield the database connection to the caller
    try:
        yield con, cur
    except Exception:
        raise
    finally:
        cur.close()
        con.close()


# create the sqlite file with admin user
def create_db(db: Path):
    # create database
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    cur = con.cursor()

    # switch to WAL for better concurrency
    pragmas = [
        "PRAGMA journal_mode = WAL;",
        "PRAGMA synchronous = NORMAL;",
        "PRAGMA busy_timeout = 5000;",
        "PRAGMA cache_size = -20000;"
    ]
    for pragma in pragmas:
        cur.execute(pragma)

    # create user table
    user_table = """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL
        );
    """
    cur.execute(user_table)

    # add admin account
    admin_statement = """
        INSERT INTO users (username, password) 
        VALUES (?, ?);
    """
    admin_credentials = ("admin", generate_password_hash(ADMIN_PASSWORD))
    cur.execute(admin_statement, admin_credentials)

    # create volunteers table
    volunteers_statement = f"""
        CREATE TABLE volunteers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            volunteer_number INTEGER NOT NULL,
            name TEXT NOT NULL,
            reason TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            note TEXT
        );
    """
    cur.execute(volunteers_statement)

    # create visitor log table
    visitor_log_statement = f"""
        CREATE TABLE visitor_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            datetime TEXT NOT NULL,
            name TEXT NOT NULL,
            reason TEXT NOT NULL,
            email TEXT,
            note TEXT
        );
    """
    cur.execute(visitor_log_statement)

    # create volunteer log table
    volunteer_log_statement = f"""
        CREATE TABLE volunteer_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            datetime TEXT NOT NULL,
            name TEXT NOT NULL,
            reason TEXT NOT NULL,
            email TEXT,
            note TEXT,
            hours REAL NOT NULL
        );
    """
    cur.execute(volunteer_log_statement)

    # create offsite log table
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

    # commit changes and close
    con.commit()
    cur.close()
    con.close()


# get a list with names of tables in db (excluding internal sqlite ones)
def get_db_tables():
    # create table list
    tables = []

    with get_db_readonly() as (con, cur):
        cur.execute("SELECT * FROM pragma_table_list();")

        # extract the custom tables
        for row in cur.fetchall():
            if not row["name"].startswith("sqlite_"):
                tables.append(row["name"])

    return tables


# pull visitor data from optional range, defaults to today's data only
def get_visitors(dates: list[str] | None = None) -> list[dict[str, str | int | None]]:
    """
    This function gathers the visitor information from provided dates.

    If there are no dates provided, only the data from today will be returned.

    :param dates: Optionally, a list of dates, like "2026-10-31".
    :return: A list of dictionaries containing visitor information.
    """

    # for function call without list of dates, add today
    if not dates:
        dates = []
        now = datetime.now()
        dates.append(now.strftime(DATE_FORMAT))

    # pull all visitors from each day in dates list
    with get_db_readonly() as (con, cur):
        visitors = []

        for date in dates:
            # create correct format datetime strings for faster queries
            start = datetime.strptime(date, DATE_FORMAT)
            end = start.replace(hour=23, minute=59, second=59)

            start_string = start.strftime(DATETIME_FORMAT)
            end_string = end.strftime(DATETIME_FORMAT)

            # query database
            query = """
                SELECT * 
                FROM visitor_log 
                WHERE datetime BETWEEN ? AND ?
            """
            parameters = (start_string, end_string)
            cur.execute(query, parameters)

            # convert sqlite3 row object to dictionary
            for row in cur.fetchall():
                visitors.append(dict(row))

    return visitors


# pull volunteer data from optional range, defaults to today's data only
def get_volunteers(dates: list[str] | None = None) -> list[dict[str, str | int | float | None]]:
    """
    This function gathers the volunteer information from provided dates.

    If there are no dates provided, only the data from only today will be returned.

    :param dates: Optionally, a list of dates, like "2026-10-31".
    :return: A list of dictionaries containing volunteer information.
    """

    # for function call without list of dates, add today
    if not dates:
        dates = []
        now = datetime.now()
        dates.append(now.strftime(DATE_FORMAT))

    # pull all volunteers from each day in dates list
    with get_db_readonly() as (con, cur):
        volunteers = []

        for date in dates:
            # create correct format datetime strings for faster queries
            start = datetime.strptime(date, DATE_FORMAT)
            end = start.replace(hour=23, minute=59, second=59)

            start_string = start.strftime(DATETIME_FORMAT)
            end_string = end.strftime(DATETIME_FORMAT)

            # query database
            query = """
                SELECT * 
                FROM volunteer_log 
                WHERE datetime BETWEEN ? AND ?
            """
            parameters = (start_string, end_string)
            cur.execute(query, parameters)

            # convert sqlite3 row object to dictionary
            for row in cur.fetchall():
                volunteers.append(dict(row))

    return volunteers


# get regular volunteers
def get_saved_volunteers():
    """
    This function gathers the information of saved volunteers.

    No parameters shall be provided.

    :return: A list of dictionaries containing volunteer information.
    """

    volunteers = []

    with get_db_readonly() as (con, cur):
        cur.execute("SELECT id, volunteer_number, name, reason, email, phone, note FROM volunteers;")

        # extract the data
        for row in cur.fetchall():
            volunteers.append(dict(row))

    return volunteers


# pull strings of days with logs
def get_dates_with_logs():
    """
    This function gathers the dates with information in the visitor and volunteer logs.

    No parameters shall be provided.

    :return: A list containing the unique dates inside both logs.
    """

    with get_db_readonly() as (con, cur):
        dates = []

        query = """
            SELECT DISTINCT substr(datetime, 1, 10) 
            AS date 
            FROM volunteer_log;
        """
        cur.execute(query)

        for row in cur.fetchall():
            dates.append(row["date"])

        query = """
            SELECT DISTINCT substr(datetime, 1, 10) 
            AS date 
            FROM visitor_log;
        """
        cur.execute(query)

        for row in cur.fetchall():
            dates.append(row["date"])

    return sorted(set(dates), reverse=True)


# generate list for sign out page
def get_sign_out_list():
    with get_db_readonly() as (con, cur):
        query = "SELECT id, datetime, name, hours FROM volunteer_log WHERE date (datetime) = date ('now', 'localtime');"
        cur.execute(query)

        volunteers = []

        for row in cur.fetchall():
            if row["hours"] != 0:
                continue

            start = datetime.strptime(row["datetime"], DATETIME_FORMAT)
            end = datetime.now()
            duration = end - start
            hours = round(duration.total_seconds() / 3600, 2)

            volunteers.append({
                "id": row["id"],
                "name": row["name"],
                "hours": hours
            })

    return volunteers


# sign out all volunteers for today
def sign_out_all():
    with get_db() as (con, cur):
        query = "SELECT id, datetime, hours FROM volunteer_log WHERE date (datetime) = date ('now', 'localtime');"
        cur.execute(query)

        volunteers = []

        for row in cur.fetchall():
            if row["hours"] != 0:
                continue

            now = datetime.now()
            duration = now - datetime.strptime(row["datetime"], DATETIME_FORMAT)
            new_hours = round(duration.total_seconds() / 3600, 2)

            volunteers.append({
                "id": row["id"],
                "hours": new_hours
            })

        for person in volunteers:
            statement = "UPDATE volunteer_log SET hours = ? WHERE id = ?"
            parameters = (person["hours"], person["id"])

            cur.execute(statement, parameters)
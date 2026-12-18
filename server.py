
"""
Columbia's COMS W4111.001 Introduction to Databases
Example Webserver
To run locally:
    python server.py
Go to http://localhost:8111 in your browser.
A debugger such as "pdb" may be helpful for debugging.
Read about it online.
"""
import os
# accessible as a variable in index.html:
from sqlalchemy import *
from sqlalchemy.pool import NullPool
from flask import Flask, request, render_template, g, redirect, Response, abort
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

tmpl_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'templates')
app = Flask(__name__, template_folder=tmpl_dir)


DATABASEURI = os.environ.get("DATABASE_URL")
if not DATABASEURI:
    raise RuntimeError("Set DATABASE_URL to a PostgreSQL connection URL.")
database_url = make_url(DATABASEURI)
if database_url.drivername == "postgresql":
    database_url = database_url.set(drivername="postgresql+psycopg2")
engine = create_engine(database_url)

#
# Example of running queries in your database
# Note that this will probably not work if you already have a table named 'test' in your database, containing meaningful data. This is only an example showing you how to run queries in your database using SQLAlchemy.
#
with engine.connect() as conn:
	create_table_command = """
	CREATE TABLE IF NOT EXISTS test (
		id serial,
		name text
	)
	"""
	res = conn.execute(text(create_table_command))
	insert_table_command = """INSERT INTO test(name) VALUES ('grace hopper'), ('alan turing'), ('ada lovelace')"""
	res = conn.execute(text(insert_table_command))
	# you need to commit for create, insert, update queries to reflect
	conn.commit()


@app.before_request
def before_request():
	"""
	This function is run at the beginning of every web request 
	(every time you enter an address in the web browser).
	We use it to setup a database connection that can be used throughout the request.

	The variable g is globally accessible.
	"""
	try:
		g.conn = engine.connect()
	except:
		print("uh oh, problem connecting to database")
		import traceback; traceback.print_exc()
		g.conn = None

@app.teardown_request
def teardown_request(exception):
	"""
	At the end of the web request, this makes sure to close the database connection.
	If you don't, the database could run out of memory!
	"""
	try:
		g.conn.close()
	except Exception as e:
		pass


#
# @app.route is a decorator around index() that means:
#   run index() whenever the user tries to access the "/" path using a GET request
#
# If you wanted the user to go to, for example, localhost:8111/foobar/ with POST or GET then you could use:
#
#       @app.route("/foobar/", methods=["POST", "GET"])
#
# PROTIP: (the trailing / in the path is important)
# 
# see for routing: https://flask.palletsprojects.com/en/1.1.x/quickstart/#routing
# see for decorators: http://simeonfranklin.com/blog/2012/jul/1/python-decorators-in-12-steps/
#

#
# This is an example of a different path.  You can see it at:
# 
#     localhost:8111/another
#
# Notice that the function name is another() rather than index()
# The functions for each app.route need to have different names
#
@app.route('/another')
def another():
	return render_template("another.html")


# Example of adding new data to the database
@app.route('/add', methods=['POST'])
def add():
	# accessing form inputs from user
	name = request.form['name']
	
	# passing params in for each variable into query
	params = {}
	params["new_name"] = name
	g.conn.execute(text('INSERT INTO test(name) VALUES (:new_name)'), params)
	g.conn.commit()
	return redirect('/')


@app.route('/login')
def login():
	abort(401)
	# Your IDE may highlight this as a problem - because no such function exists (intentionally).
	# This code is never executed because of abort().
	this_is_never_executed()

@app.route('/travelers')
def travelers():
    rows = g.conn.execute(text(
        'SELECT traveler_id, first_name, last_name, age, gender, nationality FROM traveler'
    )).fetchall()
    return render_template('travelers.html', travelers=rows)

@app.route('/travelers/new')
def new_traveler():
    return render_template('new_traveler.html')

@app.route('/travelers/add', methods=['POST'])
def add_traveler():
    params = {
        'tid': request.form['traveler_id'],
        'first': request.form['first_name'],
        'last': request.form['last_name'],
        'age': request.form['age'],
        'gender': request.form['gender'],
        'nation': request.form['nationality'],
    }
    sql = text('''
        INSERT INTO traveler(traveler_id, first_name, last_name, age, gender, nationality)
        VALUES (:tid, :first, :last, :age, :gender, :nation)
    ''')
    g.conn.execute(sql, params)
    g.conn.commit()
    return redirect('/travelers')

@app.route('/destinations')
def destinations():
    rows = g.conn.execute(text(
        'SELECT destination_id, country, city, climate FROM destination'
    )).fetchall()
    return render_template('destinations.html', destinations=rows)

@app.route('/destinations/new')
def new_destination():
    return render_template('new_destination.html')

@app.route('/destinations/add', methods=['POST'])
def add_destination():
    params = {
        'did': request.form['destination_id'],
        'country': request.form['country'],
        'city': request.form['city'],
        'climate': request.form['climate']
    }
    sql = text('''
        INSERT INTO destination(destination_id, country, city, climate)
        VALUES (:did, :country, :city, :climate)
    ''')
    g.conn.execute(sql, params)
    g.conn.commit()
    return redirect('/destinations')

@app.route("/trips")
def trips():
    rows = g.conn.execute(text(
        "SELECT trip_id, traveler_id, destination_id, start_date, end_date, duration FROM trip"
    )).fetchall()
    return render_template("trips.html", trips=rows)

@app.route("/trips/new", methods=["GET", "POST"])
def new_trip():
    if request.method == "POST":
        g.conn.execute(text("""
            INSERT INTO trip (traveler_id, destination_id, start_date, end_date)
            VALUES (:traveler, :destination, :start, :end)
        """), {
            "traveler": request.form["traveler_id"],
            "destination": request.form["destination_id"],
            "start": request.form["start_date"],
            "end": request.form["end_date"]
        })
        g.conn.commit()
        return redirect("/trips")

    travelers = g.conn.execute(text(
        "SELECT traveler_id, first_name, last_name FROM traveler ORDER BY traveler_id"
    )).fetchall()
    destinations = g.conn.execute(text(
        "SELECT destination_id, city, country FROM destination ORDER BY destination_id"
    )).fetchall()
    return render_template("new_trip.html", travelers=travelers, destinations=destinations)

@app.route('/transportations')
def transportations():
    rows = g.conn.execute(text("""
        SELECT transportation_id, trip_id, transportation_type, transportation_cost
        FROM transportation
        ORDER BY transportation_id
    """)).fetchall()
    return render_template('transportations.html', transportations=rows)

@app.route('/transportations/new', methods=['GET', 'POST'])
def new_transportation():
    if request.method == 'POST':
        params = {
            'tid': request.form['transportation_id'],
            'trip_id': int(request.form['trip_id']),
            'type': request.form['transportation_type'],
            'cost': request.form['transportation_cost'],
        }
        g.conn.execute(text("""
            INSERT INTO transportation
              (transportation_id, trip_id, transportation_type, transportation_cost)
            VALUES (:tid, :trip_id, :type, :cost)
        """), params)
        g.conn.commit()
        return redirect('/transportations')

    # fill trip dropdown
    trips = g.conn.execute(text("""
        SELECT t.trip_id,
               tr.first_name || ' ' || tr.last_name AS traveler,
               d.city || ', ' || d.country         AS destination
        FROM trip t
        JOIN traveler   tr ON tr.traveler_id   = t.traveler_id
        JOIN destination d ON d.destination_id = t.destination_id
        ORDER BY t.trip_id
    """)).fetchall()

    return render_template('new_transportation.html', trips=trips)

# -------- Accommodation: list --------
@app.route('/accommodations')
def accommodations():
    rows = g.conn.execute(text("""
        SELECT accommodation_id, trip_id, accommodation_type, accommodation_cost
        FROM accommodation
        ORDER BY accommodation_id
    """)).fetchall()
    return render_template('accommodations.html', accommodations=rows)


# -------- Accommodation: create --------
@app.route('/accommodations/new', methods=['GET', 'POST'])
def new_accommodation():
    if request.method == 'POST':
        params = {
            'aid': request.form['accommodation_id'],
            'trip_id': int(request.form['trip_id']),
            'type': request.form['accommodation_type'],
            'cost': request.form['accommodation_cost'],
        }
        g.conn.execute(text("""
            INSERT INTO accommodation
              (accommodation_id, trip_id, accommodation_type, accommodation_cost)
            VALUES (:aid, :trip_id, :type, :cost)
        """), params)
        g.conn.commit()
        return redirect('/accommodations')

    # Fill trip dropdown with friendly labels
    trips = g.conn.execute(text("""
        SELECT t.trip_id,
               tr.first_name || ' ' || tr.last_name AS traveler,
               d.city || ', ' || d.country         AS destination
        FROM trip t
        JOIN traveler   tr ON tr.traveler_id   = t.traveler_id
        JOIN destination d ON d.destination_id = t.destination_id
        ORDER BY t.trip_id
    """)).fetchall()

    return render_template('new_accommodation.html', trips=trips)

@app.route("/")
def home():
    return render_template("home.html")


@app.route("/search_trips", methods=["GET", "POST"])
def search_trips():
    # Read filters from form
    destination = request.form.get("destination", "")
    gender = request.form.get("gender", "")
    nationality = request.form.get("nationality", "")
    min_age = request.form.get("min_age", "")
    max_age = request.form.get("max_age", "")
    start = request.form.get("start_date", "")
    end = request.form.get("end_date", "")
    page = int(request.args.get("page", 1))
    limit = 5
    offset = (page - 1) * limit

    # Build SQL filters
    filters = []
    params = {}

    if destination:
        filters.append("d.city ILIKE :dest OR d.country ILIKE :dest")
        params["dest"] = f"%{destination}%"

    if gender:
        filters.append("tr.gender = :gender")
        params["gender"] = gender

    if nationality:
        filters.append("tr.nationality ILIKE :nat")
        params["nat"] = f"%{nationality}%"

    if min_age:
        filters.append("tr.age >= :min_age")
        params["min_age"] = min_age

    if max_age:
        filters.append("tr.age <= :max_age")
        params["max_age"] = max_age

    if start:
        filters.append("t.start_date >= :start")
        params["start"] = start

    if end:
        filters.append("t.end_date <= :end")
        params["end"] = end

    where_clause = " AND ".join(filters)
    if where_clause:
        where_clause = "WHERE " + where_clause

    query = f"""
        SELECT t.trip_id, tr.first_name, tr.last_name, d.city, d.country,
               t.start_date, t.end_date, t.duration
        FROM trip t
        JOIN traveler tr ON tr.traveler_id = t.traveler_id
        JOIN destination d ON d.destination_id = t.destination_id
        {where_clause}
        ORDER BY t.trip_id
        LIMIT :limit OFFSET :offset
    """
    params["limit"] = limit
    params["offset"] = offset

    rows = g.conn.execute(text(query), params).fetchall()

    # Pagination links
    next_page = page + 1 if len(rows) == limit else None
    prev_page = page - 1 if page > 1 else None

    return render_template(
        "search_trips.html",
        trips=rows,
        next_page=next_page,
        prev_page=prev_page
    )

@app.route('/cost')
def cost_summary():
    # load traveler & destination options
    travelers = g.conn.execute(text("SELECT traveler_id FROM traveler")).fetchall()
    destinations = g.conn.execute(text("SELECT destination_id FROM destination")).fetchall()
    return render_template('cost_summary.html', travelers=travelers, destinations=destinations)


@app.route('/cost/result', methods=['POST'])
def cost_summary_result():
    traveler = request.form.get('traveler_id')
    dest = request.form.get('destination_id')
    start = request.form.get('start_date')
    end = request.form.get('end_date')

    params = {
    'traveler_id': request.form.get('traveler_id') or None,
    'dest': request.form.get('destination_id') or None,
    'start': request.form.get('start_date') or None,
    'end': request.form.get('end_date') or None
    }

    query = text("""
        SELECT 
            t.traveler_id,
            SUM(
                COALESCE(a.accommodation_cost, 0) +
                COALESCE(tr.transportation_cost, 0) +
                COALESCE(f.food_cost, 0)
            ) AS total_cost
        FROM trip t
        LEFT JOIN accommodation a ON t.trip_id = a.trip_id
        LEFT JOIN transportation tr ON t.trip_id = tr.trip_id
        LEFT JOIN food f ON t.destination_id = f.destination_id
        WHERE (:traveler_id IS NULL OR t.traveler_id = :traveler_id)
          AND (:dest IS NULL OR t.destination_id = :dest)
          AND (:start IS NULL OR t.start_date >= :start)
          AND (:end IS NULL OR t.end_date <= :end)
        GROUP BY t.traveler_id
    """)

    rows = g.conn.execute(query, params).fetchall()

    return render_template('cost_summary_result.html', results=rows)



@app.route('/food')
def food():
    rows = g.conn.execute(text(
        "SELECT food_id, destination_id, food_type, food_cost FROM food"
    )).fetchall()
    return render_template('food.html', food=rows)


@app.route('/food/new')
def new_food():
    # Need destination list for dropdown
    dests = g.conn.execute(text(
        "SELECT destination_id, country, city FROM destination"
    )).fetchall()
    return render_template('new_food.html', destinations=dests)


@app.route('/food/add', methods=['POST'])
def add_food():
    params = {
        'fid': request.form['food_id'],
        'dest': request.form['destination_id'],
        'type': request.form['food_type'],
        'cost': request.form['food_cost'],
    }

    sql = text("""
        INSERT INTO food(food_id, destination_id, food_type, food_cost)
        VALUES(:fid, :dest, :type, :cost)
    """)

    g.conn.execute(sql, params)
    g.conn.commit()
    return redirect('/food')

if __name__ == "__main__":
	import click

	@click.command()
	@click.option('--debug', is_flag=True)
	@click.option('--threaded', is_flag=True)
	@click.argument('HOST', default='0.0.0.0')
	@click.argument('PORT', default=8111, type=int)
	def run(debug, threaded, host, port):
		"""
		This function handles command line parameters.
		Run the server using:

			python server.py

		Show the help text using:

			python server.py --help

		"""

		HOST, PORT = host, port
		print("running on %s:%d" % (HOST, PORT))
		app.run(host=HOST, port=PORT, debug=debug, threaded=threaded)

	run()


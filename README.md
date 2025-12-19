

Overview
This repository contains a Django project skeleton and apps for the lab assignment:
- building aggregated ORM queries
- transforming results to pandas DataFrame
- building interactive dashboards (plotly + bokeh)
- benchmarking parallel DB access

Important database note
The PostgreSQL database name must be lab6. The database is NOT created by these scripts. Do NOT run migrations that create the database automatically unless you have a lab6 database ready and accessible.

Quick setup (local)
1. Create and activate a virtual environment:
   python3 -m venv .venv
   source .venv/bin/activate
2. Install dependencies:
   pip install -r requirements.txt
3. Configure database in lab6_project/settings.py:
   update DATABASES['default'] with user, password, host, port for the lab6 db
4. Run Django migrations (ONLY IF lab6 exists):
   python manage.py migrate
5. Create a superuser:
   python manage.py createsuperuser
6. Start the development server:
   python manage.py runserver

Populate sample data
- A helper SQL file `init.sql` is provided to populate sample data (categories, products, customers, orders, order items).
- IMPORTANT: Run this only after you have run migrations and created the required tables. The SQL expects tables created by the Django models:
  - analytics_category
  - analytics_product
  - analytics_customer
  - analytics_order
  - analytics_orderitem

Load the SQL into your lab6 postgres database:
- psql -h <host> -U <user> -d lab6 -f init.sql

Example:
  export PGPASSWORD="yourpassword"
  psql -h localhost -U youruser -d lab6 -f init.sql

Notes:
- The `init.sql` script inserts ~400 products, ~450 customers, ~500 orders and ~1800 order items.
- Adjust counts or regenerate data if you want larger datasets.
- Ensure you run this against a test database; it will insert many rows.

Structure
- manage.py
- requirements.txt
- lab6_project/ (Django project)
- analytics/ (Django app with models, repo, API)
- utils/ (helpers for pandas conversion and plotting)
- benchmarks/ (scripts to run parallel DB experiments)
- templates/ (Django templates for dashboards)
- init.sql (sample data loader)

Notes
- This repository intentionally leaves database credentials empty in settings.py. Fill them before running any migrations.
- Do not create the lab6 database from these scripts. The instructor or environment should provide it.

Contact
For questions about running the project, open an issue or contact the author.
# Local database
The backend creates fidervue.sqlite3 on first launch and seeds fictional records. Changes persist between runs. Use Institution → Administration → Reset demo data to restore the initial demo. The database is deliberately excluded from source delivery. To isolate tests, set FIDERVUE_DB to an alternate SQLite path before starting the backend.

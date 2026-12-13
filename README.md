# Somnia - Sleep & Cognitive Performance Tracker

Run locally:

    pip install -r requirements.txt
    streamlit run app.py

Data is stored in `somnia.db` (SQLite) next to the app. Set `SOMNIA_DB` to use another path.

Notes
- Passwords are salted and hashed (PBKDF2-SHA256); all queries are scoped to the signed-in user.
- Reaction timing is measured server-side, so it includes a small app/network delay. Compare your own results over time.
- Pearson correlation needs at least 5 days that have both a sleep record and a test result on the same date.
- Educational self-monitoring tool, not a clinical diagnostic instrument.

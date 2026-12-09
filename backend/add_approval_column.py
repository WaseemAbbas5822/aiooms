from sqlalchemy import text
from database import engine

with engine.begin() as c:
    cols = [r[1] for r in c.execute(text("PRAGMA table_info(vendors)"))]
    if "is_approved" in cols:
        print("Column already exists. Nothing to do.")
    else:
        c.execute(text("ALTER TABLE vendors ADD COLUMN is_approved BOOLEAN DEFAULT 0"))
        c.execute(text("UPDATE vendors SET is_approved = 1"))
        print("Done: column added, existing vendors approved.")

"""Aggregate pilot signals; exclude all evidence and browser identifiers from output."""
import sqlite3
from pathlib import Path
from server import DATABASE

db = sqlite3.connect(Path(DATABASE).resolve().as_uri() + "?mode=ro", uri=True)
print("Reviews, distinct browser cookies, cookies with 2+ reviews, votes, positive votes")
print(db.execute("""WITH counts AS (
    SELECT owner,count(*) AS reviews,count(useful) AS votes,sum(useful) AS positive
    FROM reviews GROUP BY owner)
    SELECT coalesce(sum(reviews),0),count(*),coalesce(sum(reviews>1),0),
           coalesce(sum(votes),0),coalesce(sum(positive),0) FROM counts""").fetchone())
db.close()

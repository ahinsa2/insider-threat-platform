import sqlite3

conn = sqlite3.connect("instance/insider_threat.db")
print(conn.execute("SELECT username FROM users").fetchall())
conn.close()
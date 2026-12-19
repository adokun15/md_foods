import sqlite3

connection = sqlite3.connect("webhook_events.db")

cursor = connection.execute("""
    SELECT event_id, event_type, received_at
    FROM webhook_events
""")

for row in cursor.fetchall():
    print(row)

connection.close()
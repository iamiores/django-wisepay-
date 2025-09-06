import sqlite3

conn = sqlite3.connect('Mysite/db.sqlite3')
cursor = conn.cursor()

cursor.execute("DELETE FROM exchange_message WHERE order_id NOT IN (SELECT id FROM exchange_order);")
conn.commit()

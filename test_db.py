from db import get_db_connection

connection = get_db_connection()
cursor = connection.cursor()

cursor.execute("SELECT COUNT(*) AS total FROM questions")

result = cursor.fetchone()

print("Total questions:", result["total"])

cursor.close()
connection.close()
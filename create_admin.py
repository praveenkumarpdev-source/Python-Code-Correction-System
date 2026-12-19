
from getpass import getpass
from werkzeug.security import generate_password_hash
from db import get_db_connection


def create_admin():
    print("\n===== CodeFix Admin Account Setup =====\n")

    username = input("Enter admin username: ").strip()

    if not username:
        print("Username cannot be empty.")
        return

    password = getpass("Enter admin password: ")
    confirm_password = getpass("Confirm admin password: ")

    if len(password) < 10:
        print("Password must contain at least 10 characters.")
        return

    if password != confirm_password:
        print("Passwords do not match.")
        return

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT admin_id FROM admins WHERE username = %s",
            (username,)
        )

        if cursor.fetchone():
            print("This admin username already exists.")
            return

        password_hash = generate_password_hash(password)

        cursor.execute("""
            INSERT INTO admins (username, password_hash)
            VALUES (%s, %s)
        """, (username, password_hash))

        connection.commit()

        print("\nAdmin account created successfully!")

    except Exception as e:
        connection.rollback()
        print("Error creating admin:", e)

    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    create_admin()

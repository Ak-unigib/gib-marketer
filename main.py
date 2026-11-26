"""Start Freelance Manager: python main.py"""

from database import Database
from gui import FreelanceApp
from manager import FreelanceRepository


def main():
    """Open the database, then show the app window."""
    database = Database()
    app = FreelanceApp(FreelanceRepository(database))
    try:
        app.mainloop()
    finally:
        database.close()


if __name__ == "__main__":
    main()

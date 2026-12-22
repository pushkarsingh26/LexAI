from getpass import getpass
from app.core.config import PROJECT_ROOT, Settings
from app.core.database import Database
from app.services.auth import create_account

settings = Settings()
database = Database(PROJECT_ROOT / settings.database_path)
database.initialize_schema()
with database.sessions() as session:
    create_account(session, input("Username: ").strip(), getpass("Password: "))
print("Account created")

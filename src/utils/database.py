import yaml
import os
import datetime
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker
from contextlib import contextmanager

# Import table models using absolute paths, enabled by `pip install -e .`
from data.database_setup import OHLCVData, ComputedFeatures, ModelMetadata, Predictions, Trades

script_dir = os.path.dirname(os.path.abspath(__file__))

# --- PRAGMA settings for optimization ---
PRAGMA_SETTINGS = {
    'journal_mode': 'WAL',
    'synchronous': 'NORMAL',
    'cache_size': -64000,
    'mmap_size': 268435456,
    'foreign_keys': 'ON'
}

@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """
    Applies all PRAGMA settings to a new SQLite connection.
    """
    cursor = dbapi_connection.cursor()
    for key, value in PRAGMA_SETTINGS.items():
        cursor.execute(f"PRAGMA {key}={value}")
    cursor.close()

def get_engine():
    config_path = os.path.join(script_dir, '..', '..', 'config', 'config.yaml')
    try:
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
    except (FileNotFoundError, yaml.YAMLError) as e:
        raise ConnectionError(f"Failed to load or parse database configuration: {e}")

    db_path = config['paths']['database']
    db_dir = os.path.dirname(db_path)
    if not os.path.exists(db_dir):
        os.makedirs(db_dir)

    # All PRAGMA settings, including journal_mode, are handled by the event listener.
    db_url = f"sqlite:///{db_path}"
    engine = create_engine(db_url)
    return engine

ENGINE = get_engine()
SESSION_FACTORY = sessionmaker(bind=ENGINE)

@contextmanager
def session_scope():
    session = SESSION_FACTORY()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

# --- Helper Function ---
def model_to_dict(instance):
    """Converts a SQLAlchemy model instance to a dictionary."""
    if instance is None:
        return None
    return {c.name: getattr(instance, c.name) for c in instance.__table__.columns}

# --- Generic CRUD Operations ---

def create_record(record):
    """Adds a new record and returns its ID."""
    with session_scope() as session:
        session.add(record)
        session.flush()
        record_id = record.id
    return record_id

def get_record_by_id(model, record_id):
    """Retrieves a single record as a dictionary."""
    with session_scope() as session:
        record = session.get(model, record_id)
        return model_to_dict(record)

def get_all_records(model, limit=100):
    """Retrieves a list of records as dictionaries."""
    with session_scope() as session:
        records = session.query(model).limit(limit).all()
        return [model_to_dict(r) for r in records]

def update_record(model, record_id, updates):
    """Updates a record. Returns True if successful."""
    with session_scope() as session:
        record = session.get(model, record_id)
        if record:
            for key, value in updates.items():
                setattr(record, key, value)
            return True
        return False

def delete_record_by_id(model, record_id):
    """Deletes a record. Returns True if successful."""
    with session_scope() as session:
        record = session.get(model, record_id)
        if record:
            session.delete(record)
            return True
        return False

# --- Database Utility Functions ---
import shutil
import sqlite3

def backup_database():
    """
    Creates a timestamped backup of the SQLite database file.
    Returns the path to the backup file.
    """
    if not ENGINE:
        raise ConnectionError("Database engine is not initialized.")

    db_path = ENGINE.url.database
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"Database file not found at {db_path}")

    backup_dir = os.path.join(os.path.dirname(db_path), 'backups')
    if not os.path.exists(backup_dir):
        os.makedirs(backup_dir)

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_filename = f"{os.path.basename(db_path)}_{timestamp}.bak"
    backup_path = os.path.join(backup_dir, backup_filename)

    shutil.copy2(db_path, backup_path)
    return backup_path

def vacuum_database():
    """
    Runs the VACUUM command to rebuild the database file, repacking it into a minimal
    amount of disk space. This can improve performance after many deletions.
    """
    try:
        with ENGINE.connect() as connection:
            connection.execute(text("VACUUM"))
        return True
    except Exception as e:
        print(f"Error during VACUUM: {e}")
        return False

def check_integrity():
    """
    Performs an integrity check on the database.
    Returns a tuple (is_ok: bool, message: str).
    """
    try:
        with ENGINE.connect() as connection:
            result = connection.execute(text("PRAGMA integrity_check")).scalar()
        if result.lower() == 'ok':
            return (True, 'ok')
        else:
            return (False, result)
    except Exception as e:
        return (False, str(e))

# --- Main Test Block ---

if __name__ == '__main__':
    # This block can be used for quick, standalone connection tests
    print("Testing database connection...")
    try:
        engine = get_engine()
        with engine.connect() as connection:
            print("Connection successful.")
            is_ok, msg = check_integrity()
            print(f"Integrity check: {msg}")
    except Exception as e:
        print(f"Connection test failed: {e}")

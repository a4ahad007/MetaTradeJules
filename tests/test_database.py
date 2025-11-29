import unittest
import os
import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# The `src` package is now installable, so we can use absolute imports
from utils.database import (
    create_record,
    get_record_by_id,
    update_record,
    delete_record_by_id,
    check_integrity,
    vacuum_database,
    backup_database,
    set_sqlite_pragma # Import the pragma function for the test engine
)
from data.database_setup import OHLCVData, Base

class TestDatabaseIsolated(unittest.TestCase):

    def setUp(self):
        """Set up a fresh, in-memory SQLite database for each test."""
        # Using an in-memory database ensures complete isolation
        self.engine = create_engine('sqlite:///:memory:')
        # Apply the same PRAGMA settings to the test database
        set_sqlite_pragma(self.engine.raw_connection().connection, None)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

        # Monkey-patch the session factory used by the CRUD functions
        import utils.database
        self.original_session_factory = utils.database.SESSION_FACTORY
        utils.database.SESSION_FACTORY = self.Session

    def tearDown(self):
        """Clean up the database after each test."""
        Base.metadata.drop_all(self.engine)

        # Restore the original session factory
        import utils.database
        utils.database.SESSION_FACTORY = self.original_session_factory

    def test_crud_operations(self):
        """Test the full Create, Read, Update, Delete lifecycle."""
        # 1. CREATE
        test_record = OHLCVData(
            timestamp=datetime.datetime.now(datetime.UTC),
            timeframe='test', open=1, high=2, low=0, close=1.5, volume=100
        )
        record_id = create_record(test_record)
        self.assertIsNotNone(record_id)

        # 2. READ
        retrieved = get_record_by_id(OHLCVData, record_id)
        self.assertEqual(retrieved['id'], record_id)
        self.assertEqual(retrieved['close'], 1.5)

        # 3. UPDATE
        updates = {'close': 1.6, 'volume': 110}
        update_success = update_record(OHLCVData, record_id, updates)
        self.assertTrue(update_success)

        # Verify update by re-reading
        updated = get_record_by_id(OHLCVData, record_id)
        self.assertEqual(updated['close'], 1.6)
        self.assertEqual(updated['volume'], 110)

        # 4. DELETE
        delete_success = delete_record_by_id(OHLCVData, record_id)
        self.assertTrue(delete_success)

        # Verify delete
        deleted = get_record_by_id(OHLCVData, record_id)
        self.assertIsNone(deleted)

    def test_unique_constraint(self):
        """Test that the unique constraint on timestamp and timeframe works."""
        ts = datetime.datetime.now(datetime.UTC)
        rec1 = OHLCVData(timestamp=ts, timeframe='unique_test', open=1, high=1, low=1, close=1, volume=1)
        rec2 = OHLCVData(timestamp=ts, timeframe='unique_test', open=1, high=1, low=1, close=1, volume=1)

        record_id = create_record(rec1)

        # Expect an integrity error (or similar) when committing the session
        with self.assertRaises(Exception):
            create_record(rec2)

if __name__ == '__main__':
    # Note: Utility function tests are omitted as they operate on the file-based
    # database defined in the config, not the in-memory test database.
    # Testing them properly would require a more complex test setup with a temporary file.
    unittest.main()

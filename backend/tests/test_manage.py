"""Passwords and the check before the API is opened to the local network."""
import unittest
from unittest import mock

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app import manage
from app.core.config import settings
from app.core.security import hash_password, verify_password
from app.db.models import User
from app.db.session import Base


class ManageTests(unittest.TestCase):
    def setUp(self):
        engine = create_engine("sqlite://")
        Base.metadata.create_all(engine)
        self.db = Session(engine)
        self.addCleanup(engine.dispose)
        self.addCleanup(self.db.close)
        for name, password in manage.SEEDED.items():
            self.db.add(User(username=name, hashed_password=hash_password(password), role=name))
        self.db.commit()

    def test_network_stays_closed_until_every_default_is_replaced(self):
        with mock.patch.object(settings, "SECRET_KEY", type(settings).model_fields["SECRET_KEY"].default):
            self.assertEqual(len(manage.network_problems(self.db)), 3)
        with mock.patch.object(settings, "SECRET_KEY", "random"):
            manage.set_password(self.db, "admin", "a long password")
            self.assertEqual(len(manage.network_problems(self.db)), 1)
            manage.set_password(self.db, "shipper", "another password")
            self.assertEqual(manage.network_problems(self.db), [])
        user = self.db.query(User).filter(User.username == "admin").one()
        self.assertTrue(verify_password("a long password", user.hashed_password))

    def test_weak_password_and_unknown_account_are_refused(self):
        for username, password in (("admin", "short"), ("admin", "shipper123"), ("nobody", "a long password")):
            with self.assertRaises(ValueError):
                manage.set_password(self.db, username, password)


if __name__ == "__main__":
    unittest.main()

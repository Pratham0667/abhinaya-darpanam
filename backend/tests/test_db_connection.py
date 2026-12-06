from app.database import db_connection


class FakeConnection:
    closed = 0
    status = 0

    def cursor(self):
        return "cursor"


class FakePool:
    def __init__(self):
        self.connection = FakeConnection()
        self.returned = []

    def getconn(self):
        return self.connection

    def putconn(self, connection, close=False):
        self.returned.append((connection, close))


def test_pooled_connection_lease_returns_connection_once(monkeypatch):
    pool = FakePool()
    monkeypatch.setattr(db_connection, "_connection_pool", pool)

    connection = db_connection.get_connection()

    assert connection.cursor() == "cursor"
    connection.close()
    connection.close()

    assert pool.returned == [(pool.connection, False)]


def test_pooled_connection_lease_discards_broken_connection(monkeypatch):
    pool = FakePool()
    pool.connection.closed = 1
    monkeypatch.setattr(db_connection, "_connection_pool", pool)

    connection = db_connection.get_connection()
    connection.close()

    assert pool.returned == [(pool.connection, True)]

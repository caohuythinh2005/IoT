"""Storage of the device ledger: a SQLite file (one backend) or PostgreSQL (several backends).

Both connections offer execute() with `?` placeholders, begin(), commit(), rollback() and close().
Every write runs between begin() and commit(), which gives one writer at a time on either engine.
"""
import sqlite3

SHIPMENT_TRIGGERS_SQLITE = """
  CREATE TRIGGER IF NOT EXISTS shipment_history_insert AFTER INSERT ON shipments BEGIN
    INSERT INTO shipment_history VALUES(new.shipment, new.device, new.slot, new.state,
      CAST(strftime('%s','now') AS INTEGER));
  END;
  CREATE TRIGGER IF NOT EXISTS shipment_history_update AFTER UPDATE OF state ON shipments
    WHEN old.state IS NOT new.state BEGIN
    INSERT INTO shipment_history VALUES(new.shipment, new.device, new.slot, new.state,
      CAST(strftime('%s','now') AS INTEGER));
  END;
"""

SHIPMENT_TRIGGERS_POSTGRES = """
  CREATE OR REPLACE FUNCTION log_shipment_state() RETURNS trigger LANGUAGE plpgsql AS $$
  BEGIN
    INSERT INTO shipment_history(shipment, device, slot, state, at)
      VALUES(new.shipment, new.device, new.slot, new.state, floor(extract(epoch FROM clock_timestamp())));
    RETURN NULL;
  END $$;
  CREATE OR REPLACE TRIGGER shipment_history_insert AFTER INSERT ON shipments
    FOR EACH ROW EXECUTE FUNCTION log_shipment_state();
  CREATE OR REPLACE TRIGGER shipment_history_update AFTER UPDATE OF state ON shipments
    FOR EACH ROW WHEN (old.state IS DISTINCT FROM new.state) EXECUTE FUNCTION log_shipment_state();
"""


def _schema(blob: str, row_number: str, triggers: str) -> str:
    """`row_number` adds an explicit insertion order where the engine has no built-in rowid."""
    return f"""
  CREATE TABLE IF NOT EXISTS shipments(
    shipment TEXT PRIMARY KEY, device TEXT, slot INTEGER, state TEXT,
    digest TEXT, expires BIGINT, command TEXT{row_number});
  CREATE UNIQUE INDEX IF NOT EXISTS occupied_slot ON shipments(device,slot)
    WHERE state IN ('pending','ready','reserved','opening');
  CREATE TABLE IF NOT EXISTS access_cache(
    device TEXT, request TEXT, fingerprint TEXT, response TEXT,
    PRIMARY KEY(device,request));
  CREATE TABLE IF NOT EXISTS access_limits(
    device TEXT PRIMARY KEY, failures INTEGER, blocked_until BIGINT);
  CREATE TABLE IF NOT EXISTS auth_snapshots(device TEXT PRIMARY KEY, payload TEXT);
  -- When a deposit was asked for, and the last pickup grant, to undo ones the device never acted on.
  CREATE TABLE IF NOT EXISTS timers(shipment TEXT PRIMARY KEY, created BIGINT, granted BIGINT, grant_id TEXT);
  CREATE TABLE IF NOT EXISTS recipients(shipment TEXT PRIMARY KEY, phone TEXT, email TEXT);
  CREATE TABLE IF NOT EXISTS deliveries(shipment TEXT PRIMARY KEY, payload {blob}, sent INTEGER DEFAULT 0);
  -- Which backend is sending a pickup code, so that several backends send it only once.
  CREATE TABLE IF NOT EXISTS delivery_claims(shipment TEXT PRIMARY KEY, owner TEXT, until BIGINT);
  CREATE TABLE IF NOT EXISTS device_events(event_id TEXT PRIMARY KEY, payload TEXT);
  CREATE TABLE IF NOT EXISTS device_results(command TEXT PRIMARY KEY, payload TEXT);
  -- Openings an administrator asked for, until the device answers.
  CREATE TABLE IF NOT EXISTS admin_commands(command TEXT PRIMARY KEY, slot INTEGER);
  CREATE TABLE IF NOT EXISTS device_status(device TEXT PRIMARY KEY, online INTEGER);
  -- Append-only state history for statistics. Triggers keep it out of the authorization logic.
  CREATE TABLE IF NOT EXISTS shipment_history(
    shipment TEXT, device TEXT, slot INTEGER, state TEXT, at BIGINT{row_number});
  CREATE INDEX IF NOT EXISTS shipment_history_at ON shipment_history(at);
  {triggers}
  -- How far the state history has been copied to the admin log. A ledger that predates the log
  -- starts from its latest row instead of replaying old shipments.
  CREATE TABLE IF NOT EXISTS log_cursor(id INTEGER PRIMARY KEY, position BIGINT);
  INSERT INTO log_cursor SELECT 1, COALESCE(MAX(rowid),0) FROM shipment_history WHERE true
    ON CONFLICT(id) DO NOTHING;
"""


class SqliteLedger(sqlite3.Connection):
    shared = False  # one backend owns the file

    def begin(self) -> None:
        self.execute("BEGIN IMMEDIATE")

    def create_schema(self) -> None:
        self.executescript(_schema("BLOB", "", SHIPMENT_TRIGGERS_SQLITE))
        self.commit()


class PostgresLedger:
    shared = True
    LOCK = 0x4C4F434B  # advisory lock number, the same in every backend

    def __init__(self, url: str):
        import psycopg  # only needed for this engine
        self._driver, self._url = psycopg, url
        self._connection, self._in_transaction = None, False
        self._connect()

    def _connect(self) -> None:
        if self._connection is not None:
            self._connection.close()
        self._connection = self._driver.connect(
            self._url, autocommit=True, connect_timeout=10, application_name="smart-locker-ledger",
            keepalives_idle=30, keepalives_interval=10, keepalives_count=3)

    def execute(self, sql: str, parameters: tuple = ()):
        sql = sql.replace("?", "%s")
        try:
            return self._connection.execute(sql, parameters)
        except self._driver.OperationalError:
            # A hosted database drops idle connections. Inside a transaction the work is lost.
            if self._in_transaction or not self._connection.closed:
                raise
            self._connect()
            return self._connection.execute(sql, parameters)

    def begin(self) -> None:
        self.execute("BEGIN")
        self._in_transaction = True
        try:
            self.execute("SELECT pg_advisory_xact_lock(?)", (self.LOCK,))
        except Exception:
            self.rollback()
            raise

    def commit(self) -> None:
        self._in_transaction = False
        self._connection.execute("COMMIT")

    def rollback(self) -> None:
        self._in_transaction = False
        if not self._connection.closed:
            self._connection.execute("ROLLBACK")

    def create_schema(self) -> None:
        self.begin()
        try:
            self._connection.execute(_schema("BYTEA", ", rowid BIGSERIAL", SHIPMENT_TRIGGERS_POSTGRES))
            self._connection.execute("CREATE TABLE IF NOT EXISTS ledger_key(id INTEGER PRIMARY KEY, fingerprint TEXT)")
            self.commit()
        except Exception:
            self.rollback()
            raise

    def close(self) -> None:
        self._connection.close()


def open_ledger(target: str) -> SqliteLedger | PostgresLedger:
    """Opens a SQLite path or a postgresql:// URL and creates missing tables."""
    if target.startswith("postgresql://"):
        ledger = PostgresLedger(target)
    else:
        ledger = sqlite3.connect(target, check_same_thread=False, timeout=10, factory=SqliteLedger)
    ledger.create_schema()
    return ledger

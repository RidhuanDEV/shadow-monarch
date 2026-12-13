import sqlite3
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from order_unit_of_work import SCHEMA, create_order

ORDER = ("t", "a", "key", "sku", 1)


class UnitOfWorkTests(unittest.TestCase):
    def setUp(self) -> None:
        def connect() -> sqlite3.Connection:
            conn = sqlite3.connect("file:order-example?mode=memory&cache=shared", uri=True, timeout=0.05,
                                   isolation_level=None)
            self.addCleanup(conn.close)
            return conn

        self.a, self.b = connect(), connect()
        self.a.executescript(SCHEMA)
        self.a.execute("INSERT INTO grants VALUES ('t','a','sku')")
        self.a.execute("INSERT INTO stock VALUES ('t','sku',1)")

    def counts(self) -> list[int]:
        row = self.b.execute("""
            SELECT qty, (SELECT count(*) FROM intents), (SELECT count(*) FROM orders),
                   (SELECT count(*) FROM audit), (SELECT count(*) FROM outbox)
            FROM stock
        """).fetchone()
        return list(row)

    def test_every_precommit_failure_aborts(self) -> None:
        for stage in ("intent", "stock", "order", "audit", "outbox", "result"):
            def interrupt(point: str) -> None:
                if point == stage:
                    raise ConnectionError(stage)

            with self.assertRaises(ConnectionError):
                create_order(self.a, *ORDER, interrupt)
            self.assertEqual(self.counts(), [1, 0, 0, 0, 0])

    def test_two_connections_conflict_replay_and_authorization(self) -> None:
        observed = []

        def compete(point: str) -> None:
            if point == "intent":
                observed.append(create_order(self.b, *ORDER))

        status, result = create_order(self.a, *ORDER, compete)
        self.assertEqual(status, "COMMITTED")
        self.assertEqual(observed, [("IN_FLIGHT_CONFLICT", None)])
        self.assertEqual(create_order(self.b, *ORDER), ("REPLAY", result))
        self.assertEqual(create_order(self.b, *ORDER[:-1], 2)[0], "PAYLOAD_MISMATCH")
        self.assertEqual(create_order(self.b, "t", "a", "other", "sku", 1)[0], "OUT_OF_STOCK")
        self.b.execute("UPDATE grants SET actor='other'")
        with self.assertRaises(PermissionError):
            create_order(self.a, *ORDER)
        self.assertEqual(self.counts(), [0, 1, 1, 1, 1])

    def test_lost_ack_reconciles_original_key(self) -> None:
        def disconnect(point: str) -> None:
            if point == "ack":
                raise ConnectionError("Lost acknowledgement")

        self.assertEqual(create_order(self.a, *ORDER, disconnect), ("COMMIT_OUTCOME_UNKNOWN", None))
        self.assertEqual(create_order(self.b, *ORDER)[0], "REPLAY")
        self.assertEqual(self.counts(), [0, 1, 1, 1, 1])

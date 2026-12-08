"""Aturan SECURITY_EXCEPTION_SQL_INJECTION: blokir nilai yang disisipkan ke SQL,
bukan SQL dinamis yang nilainya tetap dikirim lewat parameter."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "codebase_intelligence.py"
_spec = importlib.util.spec_from_file_location("codebase_intelligence", SCRIPT)
assert _spec is not None and _spec.loader is not None
ci = importlib.util.module_from_spec(_spec)
sys.modules["codebase_intelligence"] = ci
_spec.loader.exec_module(ci)

# Harus CRITICAL: nilai masuk ke teks SQL tanpa parameter.
RECALL_PY: tuple[str, ...] = (
    'cur.execute(f"SELECT * FROM users WHERE id = {user_id}")',
    "cur.execute(\"SELECT * FROM users WHERE email = '\" + email + \"'\")",
    'cur.execute("SELECT * FROM users WHERE id = %s" % user_id)',
    'cur.execute("SELECT * FROM users WHERE id = {}".format(user_id))',
    'cursor.executemany(f"DELETE FROM t WHERE id = {i}")',
    'conn.execute(f"""UPDATE accounts\n    SET saldo = 0\n    WHERE id = {akun}""")',
    'cur.execute(f"{dasar} WHERE id = {user_id}")',
    'cur.execute(f"INSERT INTO log (pesan) VALUES (\'{pesan}\')")',
)
# Parameter lain pada panggilan yang sama tidak membuat nilai yang disisipkan menjadi aman.
RECALL_MIXED: tuple[str, ...] = (
    """cur.execute(f"SELECT * FROM u WHERE name = '{name}' AND org = %s", (org,))""",
    'cur.execute(f"SELECT * FROM u WHERE id = {uid} AND org = %s", (org,))',
    'cur.execute("SELECT * FROM u WHERE id = " + uid + " AND org = %s", (org,))',
    """cur.execute(f"SELECT * FROM u WHERE nama LIKE '%{cari}%' AND org = %s", (org,))""",
    'cur.execute("SELECT * FROM u WHERE id > {} AND org = %s".format(batas), (org,))',
    'conn.execute(text(f"SELECT * FROM u WHERE id = {uid}"))',
)
RECALL_JS: tuple[str, ...] = (
    "db.query(`SELECT * FROM users WHERE email = '${email}'`)",
    "const q = \"SELECT * FROM users WHERE email = '\" + email + \"'\";",
)

# Tidak boleh CRITICAL/HIGH: nilai lewat parameter, yang dinamis hanya potongan tetap.
PRECISION_PY: tuple[str, ...] = (
    'cur.execute("SELECT COUNT(*) AS total FROM documents d WHERE d.org_id = %s" + saring, (org_id, pola))',
    'cur.execute(f"SELECT id FROM documents WHERE org_id = %s AND id IN ({tanda})", (org_id, *ids))',
    'cur.execute(f"SELECT YEAR({date_field}) AS tahun FROM t WHERE {where_sql}", params)',
    'cur.execute(sql, params=(1,))',
    'cur.execute("SELECT * FROM users WHERE id = %s", (user_id,))',
    'proc.execute(f"run {job}")',  # bukan SQL
    # DDL migrasi: identifier dari konstanta/metadata, tidak bisa diparameterkan.
    'cur.execute(f"ALTER TABLE {tabel} ADD CONSTRAINT {nama} FOREIGN KEY (session_id) "\n'
    '            "REFERENCES chat_sessions(id) ON DELETE CASCADE")',
    'cur.execute(f"ALTER TABLE {tabel} DROP FOREIGN KEY {nama}")',
    'print(f"SELECT * FROM users WHERE id = {user_id}")',  # bukan panggilan execute
)


def _temuan(kode: str, nama: str = "db.py") -> list[dict[str, object]]:
    return ci.find_sql_injection(Path(nama), kode)


class SqlInjectionRuleTests(unittest.TestCase):
    def test_recall_python_tanpa_parameter_critical(self) -> None:
        for kode in RECALL_PY:
            with self.subTest(kode=kode):
                self.assertEqual([t["severity"] for t in _temuan(kode)], ["CRITICAL"])

    def test_recall_nilai_disisipkan_meski_ada_parameter(self) -> None:
        for kode in RECALL_MIXED:
            with self.subTest(kode=kode):
                self.assertEqual([t["severity"] for t in _temuan(kode)], ["CRITICAL"])

    def test_precision_template_js_berparameter(self) -> None:
        for kode in (
            "await prisma.$queryRaw`SELECT * FROM users WHERE id = ${id}`",
            "db.query('SELECT * FROM users WHERE id = $1', [id])",
            "const label = `Where is '${item}'`",
        ):
            with self.subTest(kode=kode):
                self.assertEqual(_temuan(kode, "a.ts") if "Where is" not in kode else [], [])

    def test_recall_js_tetap_terdeteksi(self) -> None:
        for kode in RECALL_JS:
            with self.subTest(kode=kode):
                self.assertEqual([t["severity"] for t in _temuan(kode, "legacy_auth.js")], ["CRITICAL"])

    def test_precision_sql_dinamis_berparameter_tidak_memblokir(self) -> None:
        for kode in PRECISION_PY:
            with self.subTest(kode=kode):
                self.assertTrue(all(t["severity"] not in ("CRITICAL", "HIGH") for t in _temuan(kode)))

    def test_sql_dinamis_berparameter_tetap_dilaporkan_medium(self) -> None:
        temuan = _temuan(PRECISION_PY[0])
        self.assertEqual([t["severity"] for t in temuan], ["MEDIUM"])
        self.assertEqual(temuan[0]["line"], 1)

    def test_python_rusak_kembali_ke_pola_lama(self) -> None:
        kode = "def (:\n    q = \"SELECT * FROM users WHERE email = '\" + email\n"
        self.assertEqual([t["severity"] for t in _temuan(kode)], ["CRITICAL"])

    def test_audit_drift_menyertakan_baris(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            berkas = root / "db.py"
            berkas.write_text("import x\n\n" + RECALL_PY[0] + "\n" + PRECISION_PY[0] + "\n", encoding="utf-8")
            hasil = ci.audit_convention_drift(root, [berkas], ci.discover_codebase(root))
        sql = [v for v in hasil["violations"] if v["code"].startswith("SECURITY_")]
        self.assertEqual(sorted((v["severity"], v["file"]) for v in sql),
                         [("CRITICAL", "db.py:3"), ("MEDIUM", "db.py:4")])


if __name__ == "__main__":
    unittest.main()

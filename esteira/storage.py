"""Durable API projection and ordered audit; ADK owns its separate session DB."""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


class Store:
    def __init__(self, path):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS pedidos(id TEXT PRIMARY KEY, body TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS trilha(seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    pedido_id TEXT NOT NULL, horario TEXT NOT NULL, etapa TEXT NOT NULL, detalhe TEXT NOT NULL);
            ''')

    def connect(self):
        return sqlite3.connect(self.path, timeout=30)

    def save(self, obj):
        with self.connect() as db:
            db.execute('INSERT OR REPLACE INTO pedidos VALUES (?,?)',
                       (obj['pedido_id'], json.dumps(obj, ensure_ascii=False)))

    def get(self, key):
        with self.connect() as db:
            row = db.execute('SELECT body FROM pedidos WHERE id=?', (key,)).fetchone()
        return json.loads(row[0]) if row else None

    def audit(self, key, stage, detail):
        with self.connect() as db:
            db.execute('INSERT INTO trilha(pedido_id,horario,etapa,detalhe) VALUES (?,?,?,?)',
                       (key, datetime.now(timezone.utc).isoformat(), stage,
                        json.dumps(detail, ensure_ascii=False)))

    def trail(self, key):
        with self.connect() as db:
            rows = db.execute('SELECT horario,etapa,detalhe FROM trilha WHERE pedido_id=? ORDER BY seq', (key,)).fetchall()
        return [dict(horario=a, etapa=b, detalhe=json.loads(c)) for a,b,c in rows]

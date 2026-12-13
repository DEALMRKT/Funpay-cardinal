import sqlite3
import os

class Database:
    def __init__(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True) if os.path.dirname(path) else None
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS products(
          id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL,
          description TEXT NOT NULL, price REAL NOT NULL, active INTEGER DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS orders(
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
          username TEXT, title TEXT NOT NULL, price REAL NOT NULL,
          comment TEXT, status TEXT DEFAULT 'Новый',
          created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        """)
        self.conn.commit()

    def products(self):
        return self.conn.execute("SELECT * FROM products WHERE active=1 ORDER BY id DESC").fetchall()

    def product(self, pid):
        return self.conn.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()

    def add_product(self, title, description, price):
        cur = self.conn.execute("INSERT INTO products(title,description,price) VALUES(?,?,?)",
                                (title, description, price))
        self.conn.commit()
        return cur.lastrowid

    def toggle_product(self, pid):
        self.conn.execute("UPDATE products SET active=1-active WHERE id=?", (pid,))
        self.conn.commit()

    def delete_product(self, pid):
        self.conn.execute("DELETE FROM products WHERE id=?", (pid,))
        self.conn.commit()

    def order(self, user_id, username, title, price, comment):
        cur = self.conn.execute(
            "INSERT INTO orders(user_id,username,title,price,comment) VALUES(?,?,?,?,?)",
            (user_id, username, title, price, comment))
        self.conn.commit()
        return cur.lastrowid

    def orders(self):
        return self.conn.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 30").fetchall()

    def set_status(self, oid, status):
        self.conn.execute("UPDATE orders SET status=? WHERE id=?", (status, oid))
        self.conn.commit()
        return self.conn.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()

    def user_orders(self, uid):
        return self.conn.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 20", (uid,)).fetchall()

    def stats(self):
        return self.conn.execute("""SELECT
          (SELECT COUNT(*) FROM products WHERE active=1),
          (SELECT COUNT(*) FROM orders),
          (SELECT COUNT(*) FROM orders WHERE status='Завершён'),
          (SELECT COALESCE(SUM(price),0) FROM orders WHERE status='Завершён')""").fetchone()

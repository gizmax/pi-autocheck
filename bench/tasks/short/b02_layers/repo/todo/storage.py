import sqlite3
from .model import Task

SCHEMA_VERSION = 1

def connect(path):
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT)")
    con.execute("CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0)")
    if con.execute("SELECT v FROM meta WHERE k='schema'").fetchone() is None:
        con.execute("INSERT INTO meta VALUES ('schema', ?)", (str(SCHEMA_VERSION),))
    con.commit()
    return con

def schema_version(con):
    return int(con.execute("SELECT v FROM meta WHERE k='schema'").fetchone()[0])

def insert(con, title):
    cur = con.execute("INSERT INTO tasks (title) VALUES (?)", (title,))
    con.commit()
    return Task(cur.lastrowid, title)

def all_tasks(con):
    return [Task(i, t, bool(d)) for i, t, d in con.execute("SELECT id, title, done FROM tasks ORDER BY id")]

def set_done(con, task_id, done=True):
    cur = con.execute("UPDATE tasks SET done=? WHERE id=?", (int(done), task_id))
    con.commit()
    return cur.rowcount == 1

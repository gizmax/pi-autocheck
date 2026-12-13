from . import storage

class TodoService:
    def __init__(self, path):
        self.con = storage.connect(path)

    def add(self, title):
        title = title.strip()
        if not title:
            raise ValueError("prázdný název")
        return storage.insert(self.con, title)

    def list(self, only_open=False):
        ts = storage.all_tasks(self.con)
        return [t for t in ts if not t.done] if only_open else ts

    def done(self, task_id):
        if not storage.set_done(self.con, task_id):
            raise KeyError(task_id)

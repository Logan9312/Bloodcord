class Tracked(dict):
    def __init__(self, entries):
        super().__init__(entries if isinstance(entries, dict) else dict.fromkeys(entries))
        self.used = set()

    def __contains__(self, key):
        found = super().__contains__(key)
        if found:
            self.used.add(key)
        return found

    def __getitem__(self, key):
        self.used.add(key)
        return super().__getitem__(key)

    def get(self, key, default=None):
        return self[key] if key in self else default


def track(module):
    for name, entries in vars(module).items():
        if name.isupper() and isinstance(entries, (dict, set)):
            setattr(module, name, Tracked(entries))


def unused(module, checked_elsewhere):
    return [f"{name}: {entry}" for name, entries in vars(module).items() if isinstance(entries, Tracked) and name not in checked_elsewhere
            for entry in entries if entry not in entries.used]

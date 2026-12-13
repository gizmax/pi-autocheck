import json, os
from .defaults import DEFAULTS

ENV_PREFIX = "APP_"

def load(path=None, env=None):
    env = os.environ if env is None else env
    cfg = dict(DEFAULTS)
    if path and os.path.exists(path):
        cfg.update(json.load(open(path, encoding="utf-8")))
    if ENV_PREFIX + "HOST" in env:
        cfg["host"] = env[ENV_PREFIX + "HOST"]
    if ENV_PREFIX + "PORT" in env:
        cfg["port"] = int(env[ENV_PREFIX + "PORT"])
    if ENV_PREFIX + "DEBUG" in env:
        cfg["debug"] = env[ENV_PREFIX + "DEBUG"] == "1"
    return cfg

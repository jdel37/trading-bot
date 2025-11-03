# bot/utils.py
import json, os, logging
from datetime import datetime

def ensure_dirs(paths):
    for p in paths:
        os.makedirs(p, exist_ok=True)

def setup_logger(log_file):
    logger = logging.getLogger('trading-bot')
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        fh = logging.FileHandler(log_file)
        fh.setLevel(logging.INFO)
        fmt = logging.Formatter('%(asctime)s %(levelname)s %(message)s')
        fh.setFormatter(fmt)
        logger.addHandler(fh)
    return logger

def save_state(state_file, state):
    with open(state_file, 'w') as f:
        json.dump(state, f, indent=2, default=str)

def load_state(state_file):
    if not os.path.exists(state_file):
        return {'positions': {}}
    with open(state_file) as f:
        return json.load(f)

def now_iso():
    return datetime.utcnow().isoformat() + 'Z'

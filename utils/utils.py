import os

def dir_exists(dir_path):
    return os.path.exists(dir_path)

def ensure_dir(dir_path):
    if not os.path.exists(dir_path):
        os.makedirs(dir_path)
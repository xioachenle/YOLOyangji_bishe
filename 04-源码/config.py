import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
from storage import data_dir
DATA = data_dir()
IMAGES = ROOT.parent / '02-数据集' / 'images'
WEIGHTS = ROOT / 'weights'
SICK = 0.15
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
os.environ.setdefault("OMP_NUM_THREADS", str(min(6, max(1,(os.cpu_count() or 4)//2))))
os.environ['YOLO_CONFIG_DIR'] = str(DATA / 'settings')
os.environ['YOLO_OFFLINE'] = 'true'
os.environ['YOLO_AUTOINSTALL'] = 'false'

class Config:
    FONT_PATH = str(ROOT / 'resources/fonts/msyh.ttc')
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + str(DATA / 'farm.sqlite')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_CONTENT_LENGTH = 300*1024*1024
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_HTTPONLY = True


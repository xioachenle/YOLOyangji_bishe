"""Portable local storage. Never silently replace an existing farm database."""
import hashlib
import os
from pathlib import Path
import tempfile
import socket

ROOT=Path(__file__).resolve().parent

def user_root(root):
    parent=Path(os.environ.get('LOCALAPPDATA') or Path.home()/'AppData'/'Local')
    code=hashlib.sha256(os.path.normcase(str(root.resolve())).encode()).hexdigest()[:16]
    return parent/'青禾牧场'/code

def probe(folder):
    folder.mkdir(exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile(dir=folder,prefix='.farm-check-') as f:
        f.write(b'ok')
        f.flush()

def prepare(folder):
    for sub in ('','media','settings'):
        probe(folder/sub)
    db=folder/'farm.sqlite'
    if db.exists():
        with db.open('r+b') as file:
            if file.read(16)!=b'SQLite format 3\x00':
                raise OSError('已有数据库为空或文件头异常，请检查备份')
    key=folder/'secret'
    if key.exists() and (not key.is_file() or not key.stat().st_size):
        raise OSError('会话密钥无效，请检查数据备份')
    return folder

def data_dir(root=ROOT):
    custom=os.environ.get('FARM_DATA')
    if custom:
        return prepare(Path(custom).resolve())
    local=root/'data'
    alt=user_root(root)/'data'
    try:
        (local/'farm.sqlite').stat()
    except FileNotFoundError:
        # A portable copy previously started in read-only mode keeps its own database.
        if not (alt/'farm.sqlite').exists():
            try:
                return prepare(local)
            except OSError:
                pass
        return prepare(alt)
    try:
        return prepare(local)
    except OSError as error:
        raise OSError(f'已有数据无法使用，请先备份并检查数据库及目录权限。{error} 原库保留在 {local}') from error

def log_dir(root=ROOT):
    local=root.parent/'logs'
    try:
        probe(local)
        f=local/'新版运行.log'
        if f.exists():
            with f.open('r+b'):
                pass
        return local
    except OSError:
        alt=user_root(root)/'logs'
        probe(alt)
        return alt

def ports(start):
    if not 1<=start<=65535:
        raise ValueError('端口范围为 1 至 65535')
    yield from range(start,min(start+100,65536))
    raise OSError('没有可用的本机端口，请关闭重复运行的系统或调整起始端口')

def available_port(start):
    for port in ports(start):
        with socket.socket() as check:
            try:
                check.bind(('127.0.0.1',port))
                check.listen(1)
            except OSError:
                continue
            return port

def serve_local(app,start,host='127.0.0.1'):
    from werkzeug.serving import ThreadedWSGIServer
    class LocalServer(ThreadedWSGIServer):
        # On Windows SO_REUSEADDR could bind a port already owned by another server.
        allow_reuse_address=False
    for port in ports(start):
        try:
            return LocalServer(host,port,app)
        except SystemExit as error:
            # Werkzeug closes the failed socket and exits with status 1 on bind errors.
            if error.code!=1: raise

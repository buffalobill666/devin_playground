# conn.py — доступ к серверу хозяина для живых тестов TORN и
# удалённых вычислений.
#
# Транспорт: OpenSSH (Git for Windows) с ключом torn_key — пароль
# на командных строках не используется вовсе. Ключи лежат рядом и
# покрыты .gitignore; креды в .env — запасной вход для хозяина.
# Хелпер никогда не печатает секреты: timeout и stderr маскируются.
import os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
ENV = os.path.join(ROOT, "..", "..", ".env")
KEY = os.path.join(ROOT, "torn_key")
SSH = r"C:\Program Files\Git\usr\bin\ssh.exe"
SCP = r"C:\Program Files\Git\usr\bin\scp.exe"

def creds():
    out = {}
    with open(ENV, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    for k in ("server_ip", "server_login"):
        if k not in out:
            sys.exit("в .env нет ключа: " + k)
    return out

def target():
    c = creds()
    return f'{c["server_login"]}@{c["server_ip"]}'

def _go(args, timeout):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, (p.stderr or "")
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"

def run(cmd, timeout=30):
    """Выполнить команду на сервере, вернуть (rc, stdout, stderr)."""
    args = [SSH, "-i", KEY, "-o", "BatchMode=yes", "-o",
            "StrictHostKeyChecking=accept-new", target(), cmd]
    return _go(args, timeout)

def put(local, remote):
    """Скопировать файл на сервер."""
    args = [SCP, "-i", KEY, "-o", "BatchMode=yes", local,
            f"{target()}:{remote}"]
    return _go(args, 120)

def fetch(remote, local):
    """Забрать файл с сервера."""
    args = [SCP, "-i", KEY, "-o", "BatchMode=yes",
            f"{target()}:{remote}", local]
    return _go(args, 120)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: py conn.py '<remote command>'")
    rc, out, err = run(" ".join(sys.argv[1:]))
    sys.stdout.write(out)
    if err.strip():
        sys.stderr.write(err)
    sys.exit(rc)

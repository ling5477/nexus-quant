"""仅供测试副本 Lib/sitecustomize.py 使用。限制本进程的外部文件和网络操作。"""
import atexit
import json
import os
import sys
import time


def observe():
    root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    stream = open(os.path.join(root, "observations", f"{time.time_ns()}-{os.getpid()}.jsonl"),
                  "x", encoding="utf8", buffering=1)

    def note(**data):
        stream.write(json.dumps(data) + "\n")

    def norm(value):
        return os.path.normcase(os.path.abspath(os.fsdecode(value)))

    allowed = tuple(norm(p) for p in (root, os.environ["SystemRoot"], os.devnull))
    parents = set()
    markers = set()
    folder = norm(root)
    while folder != os.path.dirname(folder):
        folder = os.path.dirname(folder)
        markers.add(os.path.join(folder, "workspace.json"))
    for folder in allowed:
        while folder != os.path.dirname(folder):
            folder = os.path.dirname(folder)
            parents.add(folder)
    source = norm(os.path.join(root, "home", "bundle", "source"))
    seen = set()

    def guard(name, path):
        if path is None or isinstance(path, int):
            return
        p = norm(path)
        if name in ("stat", "lstat") and p in parents:
            return
        # 产品沿父目录检查嵌套工作区。仅探测这些标记的元数据，读取仍由下方拒绝。
        if name in ("stat", "lstat") and p in markers:
            seen.add("ancestor-marker-stat")
            return
        if p.startswith(source + "\\") and name == "open":
            if "\\fixtures\\" not in p:
                note(denied="source")
                raise PermissionError("source")
            seen.add("public-fixture")
        if not any(p == a or p.startswith(a + "\\") for a in allowed):
            # 系统默认配置和 PATH 中不存在的目录探测可返回拒绝，但不能打开外部资料。
            note(denied=name, leaf=os.path.basename(p)[:60])
            raise PermissionError("outside")

    def audit(event, args):
        if event in ("socket.connect", "socket.bind", "socket.sendto", "socket.getaddrinfo",
                     "socket.gethostbyname", "socket.gethostbyaddr", "socket.getnameinfo"):
            note(denied=event)
            raise PermissionError("offline")
        if event in ("open", "os.listdir", "os.scandir") and args:
            guard(event, args[0])
        if event == "subprocess.Popen":
            guard(event, args[0])

    def wrap(name, fn):
        def checked(path, *args, **kwargs):
            guard(name, path)
            return fn(path, *args, **kwargs)
        return checked

    def finish():
        note(done=True, seen=sorted(seen), modules={k: sys.modules[k].__file__ for k in
             ("nq_research", "numpy", "pip") if k in sys.modules})

    note(start=True, executable=sys.executable, pid=os.getpid(), cwd=os.getcwd(),
         argv=sys.orig_argv, isolated=sys.flags.isolated)
    sys.addaudithook(audit)
    os.stat = wrap("stat", os.stat)
    os.lstat = wrap("lstat", os.lstat)
    atexit.register(finish)


if __name__ == "sitecustomize":
    observe()

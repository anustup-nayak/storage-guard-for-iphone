"""Runs a script and records every file it writes, deletes or renames, every program it starts, every network call."""
import json, os, runpy, sys

log, script = sys.argv[1:3]
fd = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_APPEND)
WATCH = {"os.remove", "os.rmdir", "shutil.rmtree", "os.truncate", "os.rename", "os.link", "os.symlink", "os.system", "os.exec",
         "os.posix_spawn", "subprocess.Popen", "socket.connect", "socket.getaddrinfo", "socket.bind"}


def watch(event, args):
    if event == "open":
        path, mode, flags = args
        if not isinstance(path, (str, bytes)) or not (flags or 0) & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC):
            return
        row = ["write", os.fsdecode(path)]
    elif event in WATCH:
        row = [event] + [[str(x) for x in a] if isinstance(a, (list, tuple)) else str(a) for a in args[:2]]
    else:
        return
    os.write(fd, (json.dumps(row) + "\n").encode())


sys.argv = sys.argv[2:]
sys.path[0] = os.path.dirname(script)
sys.addaudithook(watch)
runpy.run_path(script, run_name="__main__")

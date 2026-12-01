# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The separate process in which a plugin of another person runs. It is started with `python -I -S` and an empty environment, and talks to the monitor with one JSON object per line: it never receives a
token; every read of GitHub is asked to the monitor, which checks it. It uses only the standard library (it cannot import the monitor)."""
import importlib.util
import json
import os
import sys


def isolate_network():
    """True when this process is now without any network: on Linux, a new user and network namespace (refused by some systems). Nothing of the kind exists here for Windows or macOS."""
    if not sys.platform.startswith("linux"):
        return False
    try:
        import ctypes
        libc = ctypes.CDLL(None, use_errno=True)
        return libc.unshare(0x10000000 | 0x40000000) == 0      # CLONE_NEWUSER | CLONE_NEWNET
    except (OSError, AttributeError):
        return False


# Linux system call numbers by machine: (audit architecture, socket, setsid, setpgid, io_uring_setup). Only 64-bit interpreters.
SYSCALLS = {"x86_64": (0xC000003E, 41, 112, 109, 425), "aarch64": (0xC00000B7, 198, 157, 154, 425)}
ALLOW, REFUSE = 0x7FFF0000, 0x00050000 | 1      # SECCOMP_RET_ALLOW, SECCOMP_RET_ERRNO | EPERM


def filter_program(machine, close_unix):
    """The seccomp program [(code, jt, jf, k)] of `machine`, or None when its calls are not known. It refuses setsid() and setpgid(), so everything the plugin starts stays in the process group the
    monitor kills; with `close_unix` also AF_UNIX sockets (those that are files are not part of a network namespace) and io_uring, which could open them by another way."""
    if machine not in SYSCALLS:
        return None
    arch, socket_call, setsid_call, setpgid_call, uring_call = SYSCALLS[machine]
    load, equal, at_least, give = 0x20, 0x15, 0x35, 0x06
    program = [(load, 0, 0, 4), (equal, 1, 0, arch), (give, 0, 0, REFUSE), (load, 0, 0, 0)]
    if machine == "x86_64":
        program += [(at_least, 0, 1, 0x40000000), (give, 0, 0, REFUSE)]      # the x32 numbers of the same calls
    for call in (setsid_call, setpgid_call) + ((uring_call,) if close_unix else ()):
        program += [(equal, 0, 1, call), (give, 0, 0, REFUSE)]
    if close_unix:
        program += [(equal, 0, 3, socket_call), (load, 0, 0, 16), (equal, 0, 1, 1), (give, 0, 0, REFUSE)]      # args[0] is the family: 1 = AF_UNIX
    program.append((give, 0, 0, ALLOW))
    return program


def confine(close_unix):
    """True when the filter of filter_program() holds this process and whatever it starts. Linux only; it cannot be undone."""
    if not sys.platform.startswith("linux") or sys.maxsize <= 2 ** 32:
        return False
    try:
        import ctypes
        program = filter_program(os.uname().machine, close_unix)
        if program is None:
            return False

        class Instruction(ctypes.Structure):
            _fields_ = [("code", ctypes.c_ushort), ("jt", ctypes.c_ubyte), ("jf", ctypes.c_ubyte), ("k", ctypes.c_uint32)]

        class Program(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ushort), ("filter", ctypes.POINTER(Instruction))]

        instructions = (Instruction * len(program))(*[Instruction(*row) for row in program])
        packed = Program(len(program), instructions)
        libc = ctypes.CDLL(None, use_errno=True)
        libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_ulong]
        if libc.prctl(38, 1, None, 0, 0) != 0:      # PR_SET_NO_NEW_PRIVS
            return False
        return libc.prctl(22, 2, ctypes.addressof(packed), 0, 0) == 0      # PR_SET_SECCOMP, SECCOMP_MODE_FILTER
    except (OSError, AttributeError, ValueError):
        return False


def limit_resources(memory_mb, seconds):
    try:
        import resource
    except ImportError:      # Windows: the monitor puts this process in a Job Object instead
        return
    for kind, value in ((resource.RLIMIT_CPU, int(seconds) + 1), (getattr(resource, "RLIMIT_AS", None), int(memory_mb) * 1024 * 1024), (resource.RLIMIT_CORE, 0), (resource.RLIMIT_FSIZE, 1 << 20)):
        if kind is None:
            continue
        try:
            resource.setrlimit(kind, (value, value))
        except (OSError, ValueError):
            pass


class Context:
    """The same ctx the official plugins receive, each method answered by the monitor."""

    def __init__(self, start, ask):
        self._ask = ask
        self.owner = start.get("owner", "")
        self.now = start.get("now", 0)
        self.options = start.get("options", {})

    def repos(self):
        return self._ask("repos", [])

    def get(self, path):
        return self._ask("get", [path])

    def discussions(self):
        return self._ask("discussions", [])


def main():
    channel_in, channel_out = sys.stdin, os.fdopen(os.dup(1), "w", encoding="utf-8", newline="\n")
    os.dup2(2, 1)                      # what the plugin prints goes to the error output, never into the protocol
    sys.stdout = sys.stderr

    def send(message):
        channel_out.write(json.dumps(message) + "\n")
        channel_out.flush()

    def receive():
        line = channel_in.readline()
        if not line:
            raise SystemExit(3)
        return json.loads(line)

    start = receive()
    limit_resources(start.get("memory_mb", 256), start.get("timeout_s", 20))
    required = bool(start.get("require_network_isolation"))
    isolated = isolate_network()
    confined = confine(required)
    if required:
        isolated = isolated and confined      # a new network namespace alone leaves the sockets that are files reachable
    send({"ready": True, "network_isolated": isolated})
    if required and not isolated:
        return      # a restriction of the monitor is in force and the network is still there: the code of the plugin is never loaded

    def ask(method, args):
        send({"call": method, "args": args})
        answer = receive()
        if "error" in answer:
            raise RuntimeError(answer["error"])
        return answer["value"]

    try:
        folder = start["folder"]
        sys.path.insert(0, folder)
        spec = importlib.util.spec_from_file_location("plugin_entry", os.path.join(folder, start["entry"]))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        send({"result": module.run(Context(start, ask))})
    except BaseException as error:   # noqa: BLE001 - whatever the plugin raises is told to the monitor
        send({"failed": f"{type(error).__name__}: {error}"[:200]})


if __name__ == "__main__":
    main()

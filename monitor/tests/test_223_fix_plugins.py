# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""What a plugin of another person starts stays where it can be ended, and a restricted one cannot reach the sockets that are files."""
import os
import socket
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.plugins import plugin_worker_child as child  # noqa: E402

KERNEL = sys.platform.startswith("linux") and sys.maxsize > 2 ** 32 and os.uname().machine in child.SYSCALLS


def judge(program, number, arch, argument=0):
    """What the filter answers for a call: a very small interpreter of the four instructions it uses."""
    data = {0: number, 4: arch, 16: argument}
    value, at = 0, 0
    while True:
        code, jt, jf, k = program[at]
        if code == 0x20:
            value = data[k]
        elif code == 0x06:
            return k
        elif code == 0x15:
            at += jt if value == k else jf
        else:
            at += jt if value >= k else jf
        at += 1


class Filter(unittest.TestCase):
    def test_new_sessions_and_groups_are_refused(self):
        for machine, (arch, socket_call, setsid_call, setpgid_call, uring_call) in child.SYSCALLS.items():
            program = child.filter_program(machine, False)
            self.assertEqual(judge(program, setsid_call, arch), child.REFUSE, machine)
            self.assertEqual(judge(program, setpgid_call, arch), child.REFUSE, machine)
            self.assertEqual(judge(program, socket_call, arch, 1), child.ALLOW, machine)
            self.assertEqual(judge(program, uring_call, arch), child.ALLOW, machine)
            self.assertEqual(judge(program, 0, arch), child.ALLOW, machine)
            self.assertEqual(judge(program, 0, arch ^ 1), child.REFUSE, machine)

    def test_restricted_also_refuses_sockets_that_are_files(self):
        for machine, (arch, socket_call, setsid_call, _setpgid, uring_call) in child.SYSCALLS.items():
            program = child.filter_program(machine, True)
            self.assertEqual(judge(program, socket_call, arch, 1), child.REFUSE, machine)
            self.assertEqual(judge(program, socket_call, arch, 2), child.ALLOW, machine)
            self.assertEqual(judge(program, uring_call, arch), child.REFUSE, machine)
            self.assertEqual(judge(program, setsid_call, arch), child.REFUSE, machine)
            self.assertEqual(judge(program, 0, arch), child.ALLOW, machine)

    def test_unknown_machine_and_the_other_numbering(self):
        self.assertIsNone(child.filter_program("mips", True))
        arch = child.SYSCALLS["x86_64"][0]
        self.assertEqual(judge(child.filter_program("x86_64", False), 0x40000000 + 41, arch), child.REFUSE)


@unittest.skipUnless(KERNEL, "posix only: the filter of Linux")
class RealKernel(unittest.TestCase):
    def run_confined(self, body, close_unix, *arguments):
        script = "import os, socket, sys\nsys.path.insert(0, sys.argv[1])\nimport plugin_worker_child as child\nassert child.confine(%r)\n" % close_unix + textwrap.dedent(body)
        done = subprocess.run([sys.executable, "-I", "-c", script, str(Path(child.__file__).parent), *arguments], capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr[-600:])
        return done.stdout.split()

    def test_a_socket_that_is_a_file_cannot_be_reached(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "s")
            listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            self.addCleanup(listener.close)
            listener.bind(path)
            listener.listen(1)
            body = """
            try:
                socket.socket(socket.AF_UNIX).connect(sys.argv[2])
                print("reached")
            except PermissionError:
                print("refused")
            socket.socket(socket.AF_INET).close()
            """
            self.assertEqual(self.run_confined(body, True, path), ["refused"])

    def test_nothing_can_leave_the_group_that_is_ended(self):
        body = """
        read, write = os.pipe()
        pid = os.fork()
        if pid == 0:
            try:
                os.setsid()
                os.write(write, b"left")
            except PermissionError:
                os.write(write, b"stayed")
            os._exit(0)
        os.waitpid(pid, 0)
        print(os.read(read, 10).decode())
        """
        self.assertEqual(self.run_confined(body, False), ["stayed"])


if __name__ == "__main__":
    unittest.main()

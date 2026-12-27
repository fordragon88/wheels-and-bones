"""Запуск программы с окном так, чтобы окна не было перед человеком: на отдельном невидимом рабочем столе Windows.

Владелец 27.12.2026: «когда идут тесты игры, почему у меня всплывает окно игры. Это нельзя делать как-то в фоне?»
Почему не иначе: окно «за краем экрана» (--position) Godot при создании возвращает на экран, видна его треть; свёрнутое
он перестаёт рисовать; скрытое (SW_HIDE) игра может показать сама. Окно на другом рабочем столе человеку не видно, фокус,
мышь и клавиатуру не забирает, а видеокарта рисует в него как обычно.

Из питона — как subprocess:   import hidden_run
                              hidden_run.run([GODOT, "--path", …], capture_output=True, text=True, timeout=600)
                              hidden_run.Popen([GODOT, …], stdout=файл)
Из строки:                    python -X utf8 godot/tools/hidden_run.py <программа> <параметры …>
Остановили запуск (timeout, kill) — вместе с ним закрывается и программа. Не Windows — запуск обычный.
Окно с ошибкой на том столе тоже никто не увидит и не закроет, поэтому timeout указывать всегда."""
import os
import subprocess
import sys

DESK = "wnb_tests"                                     # один стол на все запуски: открыт, пока жив хоть один


def wrap(cmd):
    """Команда → та же команда через этот файл."""
    cmd = [str(c) for c in cmd]
    return [sys.executable, "-X", "utf8", os.path.abspath(__file__)] + cmd if os.name == "nt" else cmd


def run(cmd, **kw):
    return subprocess.run(wrap(cmd), **kw)


def Popen(cmd, **kw):
    return subprocess.Popen(wrap(cmd), **kw)


def _start(cmd):
    """Запустить cmd на столе DESK, дождаться, вернуть код выхода."""
    import ctypes
    from ctypes import wintypes as w
    u32, k32 = ctypes.WinDLL("user32", use_last_error=True), ctypes.WinDLL("kernel32", use_last_error=True)

    class STARTUPINFO(ctypes.Structure):
        _fields_ = [("cb", w.DWORD), ("lpReserved", w.LPWSTR), ("lpDesktop", w.LPWSTR), ("lpTitle", w.LPWSTR),
                    ("dwX", w.DWORD), ("dwY", w.DWORD), ("dwXSize", w.DWORD), ("dwYSize", w.DWORD),
                    ("dwXCountChars", w.DWORD), ("dwYCountChars", w.DWORD), ("dwFillAttribute", w.DWORD),
                    ("dwFlags", w.DWORD), ("wShowWindow", w.WORD), ("cbReserved2", w.WORD), ("lpReserved2", w.LPVOID),
                    ("hStdInput", w.HANDLE), ("hStdOutput", w.HANDLE), ("hStdError", w.HANDLE)]

    class PROCESS_INFORMATION(ctypes.Structure):
        _fields_ = [("hProcess", w.HANDLE), ("hThread", w.HANDLE), ("dwProcessId", w.DWORD), ("dwThreadId", w.DWORD)]

    class LIMITS(ctypes.Structure):                    # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
        _fields_ = [("t1", ctypes.c_int64), ("t2", ctypes.c_int64), ("LimitFlags", w.DWORD), ("mn", ctypes.c_size_t),
                    ("mx", ctypes.c_size_t), ("n", w.DWORD), ("aff", ctypes.c_size_t), ("prio", w.DWORD),
                    ("sched", w.DWORD), ("io", ctypes.c_uint64 * 6), ("m", ctypes.c_size_t * 4)]

    def need(ok, what):
        if not ok:
            e = ctypes.get_last_error()
            raise SystemExit(f"hidden_run: {what}: ошибка Windows {e} ({ctypes.FormatError(e).strip()})")
        return ok

    u32.CreateDesktopW.restype = w.HANDLE
    u32.CreateDesktopW.argtypes = [w.LPCWSTR, w.LPCWSTR, w.LPVOID, w.DWORD, w.DWORD, w.LPVOID]
    k32.CreateJobObjectW.restype = w.HANDLE
    k32.CreateJobObjectW.argtypes = [w.LPVOID, w.LPCWSTR]
    k32.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD]
    k32.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    k32.GetStdHandle.restype = w.HANDLE
    k32.SetHandleInformation.argtypes = [w.HANDLE, w.DWORD, w.DWORD]
    k32.CreateProcessW.argtypes = [w.LPCWSTR, w.LPWSTR, w.LPVOID, w.LPVOID, w.BOOL, w.DWORD, w.LPVOID, w.LPCWSTR,
                                   ctypes.POINTER(STARTUPINFO), ctypes.POINTER(PROCESS_INFORMATION)]
    k32.ResumeThread.argtypes = k32.CloseHandle.argtypes = [w.HANDLE]
    k32.TerminateProcess.argtypes = [w.HANDLE, w.UINT]
    k32.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
    k32.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]

    need(u32.CreateDesktopW(DESK, None, None, 0, 0x10000000, None), "рабочий стол")          # есть — откроет его
    job = need(k32.CreateJobObjectW(None, None), "задание")
    lim = LIMITS()
    lim.LimitFlags = 0x2000                            # KILL_ON_JOB_CLOSE: не стало нас — не стало и программы
    need(k32.SetInformationJobObject(job, 9, ctypes.byref(lim), ctypes.sizeof(lim)), "предел задания")

    os.environ["WNB_HIDDEN"] = "1"                     # без этой метки tests/shots.gd съёмку не начнёт
    si, pi = STARTUPINFO(), PROCESS_INFORMATION()
    si.cb, si.lpDesktop, si.dwFlags = ctypes.sizeof(si), "winsta0\\" + DESK, 0x100           # USESTDHANDLES
    hs = [k32.GetStdHandle(w.DWORD(n & 0xFFFFFFFF)) for n in (-10, -11, -12)]
    for h in hs:
        if h:
            k32.SetHandleInformation(h, 1, 1)          # вывод программы — туда же, куда наш
    si.hStdInput, si.hStdOutput, si.hStdError = hs
    line = ctypes.create_unicode_buffer(subprocess.list2cmdline(cmd))
    need(k32.CreateProcessW(None, line, None, None, True, 0x4, None, None, ctypes.byref(si), ctypes.byref(pi)),
         "не запускается " + cmd[0])                   # 0x4 — остановленной: сперва в задание
    if not k32.AssignProcessToJobObject(job, pi.hProcess):
        e = ctypes.get_last_error()
        k32.TerminateProcess(pi.hProcess, 1)
        raise SystemExit(f"hidden_run: программа не вошла в задание: ошибка Windows {e}")
    k32.ResumeThread(pi.hThread)
    while k32.WaitForSingleObject(pi.hProcess, 200) == 0x102:                                # короткими ожиданиями: Ctrl+C
        pass
    code = w.DWORD()
    k32.GetExitCodeProcess(pi.hProcess, ctypes.byref(code))
    return code.value


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        sys.exit(0 if len(sys.argv) > 1 else 2)
    if os.name != "nt":
        sys.exit(subprocess.run(sys.argv[1:]).returncode)
    c = _start(sys.argv[1:])
    sys.exit(c if c < 1 << 31 else c - (1 << 32))      # 0xC0000005 и подобные — как есть

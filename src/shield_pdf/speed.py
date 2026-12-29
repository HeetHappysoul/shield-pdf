"""Asks Windows not to hold this program back.

Windows 11 can move a program without a window to its slow cores. On the PC that this
was built on, that made one OCR reading take 29 seconds instead of 4 to 5.
"""

import sys


def full_speed() -> None:
    """Only changes this process. Does nothing on other systems."""
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import wintypes

    class State(ctypes.Structure):
        _fields_ = [
            ("version", wintypes.ULONG),
            ("control", wintypes.ULONG),
            ("state", wintypes.ULONG),
        ]

    execution_speed, power_throttling = 1, 4  # names and numbers from the Windows docs
    state = State(1, execution_speed, 0)
    kernel = ctypes.WinDLL("kernel32")
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.SetProcessInformation.argtypes = [
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.c_void_p,
        wintypes.DWORD,
    ]
    kernel.SetProcessInformation(
        kernel.GetCurrentProcess(),
        power_throttling,
        ctypes.byref(state),
        ctypes.sizeof(state),
    )

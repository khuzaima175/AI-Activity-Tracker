"""A hidden Windows message listener for confirmed suspend/wake/session endings.

It observes notifications only: it cannot suspend, wake, or shut down the PC.
Reference: Microsoft WM_POWERBROADCAST and WM_ENDSESSION documentation.
"""
import os
import threading


def power_event_for_message(message, wparam, lparam):
    """Pure mapping; cancelled shutdowns and app-only restarts are not power ends."""
    if message == 0x0218:  # WM_POWERBROADCAST
        return {0x0004:'suspend',0x0012:'resume',0x0006:'resume',0x0007:'resume'}.get(wparam)
    if message == 0x0016 and wparam:  # WM_ENDSESSION
        if lparam & 0x0001:  # ENDSESSION_CLOSEAPP is Restart Manager, not PC off
            return None
        return 'logoff' if lparam & 0x80000000 else 'shutdown'
    return None


class PowerEventMonitor:
    def __init__(self, callback):
        self.callback=callback
        self.thread=None
        self.hwnd=None
        self._ready=threading.Event()

    def start(self):
        if os.name != 'nt' or self.thread:
            return
        self.thread=threading.Thread(target=self._listen,name='ComputerPowerEvents',daemon=True)
        self.thread.start()

    def _listen(self):
        import win32api, win32con, win32gui
        class_name=f'SilentAuditorPower-{os.getpid()}-{id(self)}'
        instance=win32api.GetModuleHandle(None)
        def window_proc(hwnd,message,wparam,lparam):
            if message == win32con.WM_QUERYENDSESSION:
                return 1  # Never veto shutdown or show a prompt.
            event=power_event_for_message(message,wparam,lparam)
            if event:
                try:self.callback(event)
                except Exception as error:
                    print(f'[Power monitor] {event} persistence failed: {type(error).__name__}')
                return 1 if message == win32con.WM_POWERBROADCAST else 0
            if message == win32con.WM_CLOSE:
                win32gui.DestroyWindow(hwnd)
                return 0
            if message == win32con.WM_DESTROY:
                win32gui.PostQuitMessage(0)
                return 0
            return win32gui.DefWindowProc(hwnd,message,wparam,lparam)
        try:
            wc=win32gui.WNDCLASS()
            wc.hInstance=instance
            wc.lpszClassName=class_name
            wc.lpfnWndProc=window_proc
            win32gui.RegisterClass(wc)
            # Hidden top-level window: message-only windows do not receive broadcasts.
            self.hwnd=win32gui.CreateWindowEx(0,class_name,'',0,0,0,0,0,0,0,instance,None)
            self._ready.set()
            win32gui.PumpMessages()
        except Exception:
            self._ready.set()
        finally:
            self.hwnd=None
            try:win32gui.UnregisterClass(class_name,instance)
            except Exception:pass

    def stop(self):
        self._ready.wait(timeout=1)
        if self.hwnd:
            import win32con, win32gui
            try:win32gui.PostMessage(self.hwnd,win32con.WM_CLOSE,0,0)
            except Exception:pass
        if self.thread:
            self.thread.join(timeout=1)
            if not self.thread.is_alive():
                self.thread=None
                self._ready.clear()

import os
import sys
import traceback
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import scrolledtext


CRASH_LOG_DIRECTORY = Path(r"C:\\Windows\\Logs\\audioleadmaker_crashlogs")


def write_crashlog(exception, traceback_text=None):
    if isinstance(exception, BaseException):
        exception_text = "".join(traceback.format_exception(type(exception), exception, exception.__traceback__))
    else:
        exception_text = str(exception)
    if traceback_text:
        exception_text = traceback_text

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    filename = f"audioleadmaker_crash_{timestamp}.log"
    primary_error = None

    try:
        CRASH_LOG_DIRECTORY.mkdir(parents=True, exist_ok=True)
        log_path = CRASH_LOG_DIRECTORY / filename
        log_path.write_text(exception_text, encoding="utf-8")
        return log_path, None
    except OSError as error:
        primary_error = error

    local_app_data = os.environ.get("LOCALAPPDATA")
    fallback_root = Path(local_app_data) if local_app_data else Path.home() / "AppData" / "Local"
    fallback_directory = fallback_root / "AudioLeadMaker" / "crashlogs"
    fallback_directory.mkdir(parents=True, exist_ok=True)
    log_path = fallback_directory / filename
    log_path.write_text(exception_text, encoding="utf-8")
    return log_path, primary_error


def open_crashlog(path):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Crashlog not found: {path}")
    if sys.platform == "win32":
        os.startfile(str(path))
    else:
        import subprocess
        subprocess.Popen(["xdg-open", str(path)])


def show_crash_dialog(parent, exception, traceback_text=None, close_callback=None, title="audioleadmaker error"):
    log_path, log_directory_error = write_crashlog(exception, traceback_text)
    window = tk.Toplevel(parent) if parent is not None else tk.Tk()
    window.title(title)
    window.geometry("680x460")
    window.minsize(540, 360)
    window.configure(bg="#191c25")
    window.attributes("-topmost", True)
    window.protocol("WM_DELETE_WINDOW", lambda: close_application())

    def close_application():
        try:
            window.destroy()
        finally:
            if close_callback:
                close_callback()
            elif parent is None:
                root.quit()

    heading = tk.Label(window, text="audioleadmaker encountered an error", bg="#191c25", fg="#f0f1f7", font=("Segoe UI", 16, "bold"))
    heading.pack(anchor="w", padx=20, pady=(18, 8))
    description = tk.Label(window, text="A crash report has been saved. You can open it before closing the application.", bg="#191c25", fg="#b5bdce", font=("Segoe UI", 10), wraplength=630, justify="left")
    description.pack(anchor="w", padx=20, pady=(0, 10))
    path_label = tk.Label(window, text=str(log_path), bg="#191c25", fg="#8eafe8", font=("Segoe UI", 9), wraplength=630, justify="left")
    path_label.pack(anchor="w", padx=20, pady=(0, 10))

    if log_directory_error:
        warning = tk.Label(window, text="Windows denied access to the requested folder. The crashlog was saved in your local app data folder instead.", bg="#191c25", fg="#e7bd77", font=("Segoe UI", 9), wraplength=630, justify="left")
        warning.pack(anchor="w", padx=20, pady=(0, 8))

    details = scrolledtext.ScrolledText(window, bg="#101219", fg="#dce1ec", insertbackground="#ffffff", relief="flat", wrap="word", font=("Consolas", 9), height=12)
    details.pack(fill="both", expand=True, padx=20, pady=(0, 14))
    if isinstance(exception, BaseException):
        details.insert("1.0", "".join(traceback.format_exception(type(exception), exception, exception.__traceback__)))
    else:
        details.insert("1.0", str(exception))
    if traceback_text:
        details.delete("1.0", "end")
        details.insert("1.0", traceback_text)
    details.configure(state="disabled")

    buttons = tk.Frame(window, bg="#191c25")
    buttons.pack(fill="x", padx=20, pady=(0, 18))

    def open_log():
        try:
            open_crashlog(log_path)
        except Exception as error:
            details.configure(state="normal")
            details.insert("end", f"\\n\\nCould not open crashlog: {error}")
            details.configure(state="disabled")

    open_button = tk.Button(buttons, text="open crashlog", command=open_log, bg="#354b6c", fg="#ffffff", activebackground="#45628d", activeforeground="#ffffff", relief="flat", padx=16, pady=8)
    open_button.pack(side="left")
    close_button = tk.Button(buttons, text="close application", command=close_application, bg="#8c4148", fg="#ffffff", activebackground="#a34e57", activeforeground="#ffffff", relief="flat", padx=16, pady=8)
    close_button.pack(side="right")

    window.grab_set()
    window.focus_force()
    if parent is None:
        root = window
        root.mainloop()
    else:
        parent.wait_window(window)
    return log_path

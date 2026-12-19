"""Skydive desktop app (Windows). Build it into Skydive.exe with build_windows.bat,
or download the ready-made .exe from the GitHub Actions run.

The agent runs in a worker thread so the window stays responsive. Risky actions
open a confirmation dialog in the window; the worker waits for your answer.
The API key is typed into the window, kept in memory only, and never written to disk.
"""
import os
import queue
import threading
import tkinter as tk
from tkinter import messagebox, ttk

import agent
import safety

PROVIDERS = {
    "OpenAI": ("openai", "OPENAI_API_KEY"),
    "Anthropic (Claude)": ("anthropic", "ANTHROPIC_API_KEY"),
}


class SkydiveApp:
    def __init__(self, root):
        self.root = root
        root.title("Skydive — وكيل سطح المكتب")
        root.geometry("640x560")
        root.minsize(520, 480)
        root.configure(padx=14, pady=12)

        self.events = queue.Queue()
        self.worker = None
        self.stop_event = threading.Event()

        ttk.Label(root, text="الهدف (بالعربية أو الإنجليزية):").pack(anchor="e")
        self.goal = ttk.Entry(root, justify="right")
        self.goal.pack(fill="x", pady=(2, 8))
        self.goal.insert(0, "افتح المفكرة واكتب مرحبا")

        row = ttk.Frame(root)
        row.pack(fill="x", pady=(0, 8))
        ttk.Label(row, text="المزوّد:").pack(side="left")
        self.provider = ttk.Combobox(row, values=list(PROVIDERS), state="readonly", width=20)
        self.provider.set("OpenAI")
        self.provider.pack(side="left", padx=6)
        ttk.Label(row, text="مفتاح API:").pack(side="left", padx=(12, 0))
        self.key = ttk.Entry(row, show="•", width=30)
        self.key.pack(side="left", fill="x", expand=True, padx=6)

        btns = ttk.Frame(root)
        btns.pack(fill="x", pady=(0, 8))
        self.start_btn = ttk.Button(btns, text="ابدأ", command=self.start)
        self.start_btn.pack(side="right")
        self.stop_btn = ttk.Button(btns, text="أوقف", command=self.stop, state="disabled")
        self.stop_btn.pack(side="right", padx=6)
        self.status = ttk.Label(btns, text="جاهز")
        self.status.pack(side="left")

        self.log_box = tk.Text(root, height=18, wrap="word", state="disabled")
        self.log_box.pack(fill="both", expand=True)

        ttk.Label(
            root,
            text="للإيقاف الفوري: انقل الفأرة إلى الزاوية العلوية اليسرى من الشاشة.",
        ).pack(anchor="w", pady=(6, 0))

        root.after(100, self.pump)

    # ----- worker side (background thread) -----
    def start(self):
        goal = self.goal.get().strip()
        key = self.key.get().strip()
        provider_name = self.provider.get()
        if not goal:
            messagebox.showwarning("تنبيه", "اكتب الهدف أولًا.")
            return
        provider, env_name = PROVIDERS[provider_name]
        if provider != "mock" and not key and not os.environ.get(env_name):
            messagebox.showwarning("تنبيه", "أدخل مفتاح API أولًا.")
            return

        if key:
            os.environ[env_name] = key  # memory only, for this run
        os.environ["SKYDIVE_PROVIDER"] = provider

        self.stop_event.clear()
        self.set_running(True)
        self.log(f"بدأت: {goal}")
        self.worker = threading.Thread(target=self._work, args=(goal,), daemon=True)
        self.worker.start()

    def _work(self, goal):
        try:
            agent.run(
                goal,
                confirm=self._ask_in_ui,
                log=lambda text: self.events.put(("log", str(text))),
                stop=self.stop_event,
            )
        except Exception as exc:  # show errors in the window instead of crashing
            self.events.put(("log", f"خطأ: {type(exc).__name__}: {exc}"))
        finally:
            self.events.put(("done", None))

    def _ask_in_ui(self, reason, action):
        answer = {"ok": False}
        done = threading.Event()
        self.events.put(("ask", (reason, action, answer, done)))
        done.wait()
        return answer["ok"]

    # ----- UI side (main thread) -----
    def stop(self):
        self.stop_event.set()
        self.log("جارٍ الإيقاف...")

    def pump(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "log":
                    self.log(payload)
                elif kind == "ask":
                    reason, action, answer, done = payload
                    answer["ok"] = messagebox.askyesno(
                        "موافقة مطلوبة",
                        f"{reason}\n\nالإجراء: {action}\n\nهل تسمح بتنفيذه؟",
                    )
                    done.set()
                elif kind == "done":
                    self.set_running(False)
                    self.log("انتهت العملية.")
        except queue.Empty:
            pass
        self.root.after(100, self.pump)

    def set_running(self, running):
        self.start_btn.configure(state="disabled" if running else "normal")
        self.stop_btn.configure(state="normal" if running else "disabled")
        self.status.configure(text="يعمل..." if running else "جاهز")

    def log(self, text):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", text + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")


def main():
    root = tk.Tk()
    SkydiveApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

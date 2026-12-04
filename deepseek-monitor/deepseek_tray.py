import sys, json, time, threading, tkinter as tk
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from deepseek_balance import load_config, save_config, get_balance

class DeepSeekCornerMonitor:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("DeepSeek")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.90)
        self.config = load_config()
        self.api_key = self.config.get("api_key", "")
        self.interval = max(self.config.get("update_interval", 120), 30)
        self.running = True

        self.bg = "#111122"
        self.accent = "#4D6BFE"
        self.green = "#00d68f"
        self.yellow = "#ffaa00"
        self.red = "#ff4757"
        self.dim = "#5a5a70"

        self.root.configure(bg=self.bg)

        # Title bar
        bar = tk.Frame(self.root, bg="#0a0a1a", height=22)
        bar.pack(fill=tk.X, side=tk.TOP)
        bar.pack_propagate(False)
        tk.Label(bar, text="DeepSeek", bg="#0a0a1a", fg=self.accent,
                 font=("Microsoft YaHei UI", 8, "bold")).pack(side=tk.LEFT, padx=(8,0))
        tk.Label(bar, text=chr(0x2715), bg="#0a0a1a", fg=self.dim,
                 font=("Segoe UI", 9), cursor="hand2").pack(side=tk.RIGHT, padx=(0,8))
        for c in bar.winfo_children():
            if isinstance(c, tk.Label) and c.cget("font") == "Segoe UI 9":
                c.bind("<Button-1>", lambda e: self._close())
        bar.bind("<Button-1>", self._drag_start)
        bar.bind("<B1-Motion>", self._drag_move)

        # Balance
        self.label = tk.Label(self.root, text="...", bg=self.bg, fg=self.green,
                              font=("Consolas", 28, "bold"))
        self.label.pack(padx=16, pady=(6,10))
        self.label.bind("<Button-1>", lambda e: self._async_fetch())
        self.label.configure(cursor="hand2")
        self.root.bind("<Button-3>", self._menu)

        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"160x68+{sw-174}+{sh-110}")

        self._update_thread = threading.Thread(target=self._update_loop, daemon=True)
        self._update_thread.start()
        self.root.after(300, self._async_fetch)
        self.root.protocol("WM_DELETE_WINDOW", self._close)

    def _drag_start(self, e): self._dx, self._dy = e.x, e.y
    def _drag_move(self, e):
        self.root.geometry(f"+{self.root.winfo_x()+e.x-self._dx}+{self.root.winfo_y()+e.y-self._dy}")

    def _menu(self, e):
        m = tk.Menu(self.root, tearoff=0, bg="#1a1a30", fg="#e8e8f0",
                    activebackground=self.accent, activeforeground="#fff")
        m.add_command(label="刷新", command=self._async_fetch)
        m.add_command(label="设置", command=self._settings)
        m.add_separator()
        m.add_command(label="退出", command=self._close)
        m.tk_popup(e.x_root, e.y_root)

    def _settings(self):
        win = tk.Toplevel(self.root)
        win.title("设置")
        win.geometry("380x260")
        win.configure(bg=self.bg)
        win.attributes("-topmost", True)
        tk.Label(win, text="API Key:", bg=self.bg, fg="#e8e8f0",
                 font=("Microsoft YaHei UI", 9)).pack(pady=(12,2), padx=14, anchor="w")
        mk = self.api_key[:8]+"..."+self.api_key[-4:] if len(self.api_key)>12 else self.api_key
        kv = tk.StringVar(value=mk)
        ke = tk.Entry(win, textvariable=kv, width=40, show="*",
                      bg="#1a1a30", fg="#e8e8f0", insertbackground="#e8e8f0", font=("Consolas", 9))
        ke.pack(pady=(2,8), padx=14)
        ke.bind("<FocusIn>", lambda e: (ke.delete(0,tk.END), ke.insert(0,self.api_key), ke.configure(show="")))
        ke.bind("<FocusOut>", lambda e: (ke.delete(0,tk.END), ke.insert(0,mk), ke.configure(show="*")))
        tk.Label(win, text="刷新间隔 (秒):", bg=self.bg, fg="#e8e8f0",
                 font=("Microsoft YaHei UI", 9)).pack(pady=(4,2), padx=14, anchor="w")
        iv = tk.IntVar(value=self.interval)
        tk.Spinbox(win, from_=30, to=3600, textvariable=iv, width=8,
                   bg="#1a1a30", fg="#e8e8f0", font=("Consolas", 9)).pack(pady=(2,8), padx=14, anchor="w")
        def save():
            nk = ke.get().strip()
            if nk and "..." not in nk: self.api_key = nk; self.config["api_key"] = nk
            self.interval = iv.get(); self.config["update_interval"] = self.interval
            save_config(self.config); self._async_fetch(); win.destroy()
        bf = tk.Frame(win, bg=self.bg)
        bf.pack(pady=(4,12))
        tk.Button(bf, text="保存", command=save, bg=self.accent, fg="#fff",
                  font=("Microsoft YaHei UI", 9,"bold"), width=10, cursor="hand2").pack(side=tk.LEFT, padx=4)
        tk.Button(bf, text="取消", command=win.destroy, bg="#333355", fg="#e8e8f0",
                  font=("Microsoft YaHei UI", 9), width=10, cursor="hand2").pack(side=tk.LEFT, padx=4)

    def _async_fetch(self):
        if not self.api_key:
            self.label.configure(text="?", fg=self.red); return
        self.label.configure(text="...", fg=self.dim)
        threading.Thread(target=self._fetch_thread, daemon=True).start()

    def _fetch_thread(self):
        try:
            data = get_balance(self.api_key)
            self.root.after(0, self._render, data)
        except Exception:
            self.root.after(0, self.label.configure, {"text":"err","fg":self.red})

    def _update_loop(self):
        while self.running:
            time.sleep(self.interval)
            if self.running and self.api_key:
                try:
                    data = get_balance(self.api_key)
                    self.root.after(0, self._render, data)
                except Exception:
                    pass

    def _render(self, data):
        if "error" in data:
            self.label.configure(text="err", fg=self.red); return
        infos = data.get("balance_infos", [])
        if not infos:
            self.label.configure(text="--", fg=self.dim); return
        total = sum(float(i.get("total_balance",0)) for i in infos)
        self.label.configure(text=f"\u00a5{total:.2f}", fg=self.green)

    def _close(self):
        self.running = False; self.root.destroy()

    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    DeepSeekCornerMonitor().run()

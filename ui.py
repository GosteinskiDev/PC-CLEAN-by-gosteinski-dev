from __future__ import annotations

import threading
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from cleaner import analyze, cleanup
from utils import format_bytes, write_log
from pathlib import Path

class CleanerApp:
    def __init__(self) -> None:
        self.root = tk.Tk()
        self.root.title("PC CLEANER")
        self.root.geometry("720x460")
        self.root.minsize(680, 420)
        icon_path = Path(__file__).resolve().parent / "meuicone.ico"
        self.root.iconbitmap(default=str(icon_path))
        

        # Dark + purple palette
        self.colors = {
            "bg": "#0f0f14",
            "panel": "#171722",
            "panel_alt": "#1d1d2b",
            "text": "#ffffff",
            "text2": "#8a2be2",
            "muted": "#beb7d9",
            "accent": "#8a2be2",
            "accent_hover": "#9f4dff",
            "danger": "#ff4d8d",
            "log_bg": "#0c0c12",
        }

        self.clean_temp_var = tk.BooleanVar(value=True)
        self.clean_recycle_var = tk.BooleanVar(value=True)
        self.clean_recent_var = tk.BooleanVar(value= False)
        self.clean_shader_var = tk.BooleanVar(value= False)

        self._setup_theme()
        self._build_ui()

    def _setup_theme(self) -> None:
        self.root.configure(bg=self.colors["bg"])

        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure("App.TFrame", background=self.colors["bg"])
        style.configure("Card.TLabelframe", background=self.colors["panel"], foreground=self.colors["text"])
        style.configure("Card.TLabelframe.Label", background=self.colors["panel"], foreground=self.colors["text"])

        style.configure("Title.TLabel", background=self.colors["bg"], foreground=self.colors["text"], font=("Segoe UI", 16, "bold"))
        style.configure("Text.TLabel", background=self.colors["bg"], foreground=self.colors["muted"], font=("Segoe UI", 10))

        style.configure(
            "Accent.TButton",
            background=self.colors["accent"],
            foreground=self.colors["text"],
            borderwidth=0,
            focusthickness=0,
            padding=(12, 8),
            font=("Segoe UI", 10, "bold"),
        )
        style.map(
            "Accent.TButton",
            background=[("active", self.colors["accent_hover"]), ("disabled", "#4f2c77")],
            foreground=[("disabled", "#d4c9f0")],
        )

        style.configure(
            "Purple.Horizontal.TProgressbar",
            troughcolor=self.colors["panel_alt"],
            background=self.colors["accent"],
            bordercolor=self.colors["panel_alt"],
            lightcolor=self.colors["accent"],
            darkcolor=self.colors["accent"],
        )

    def _build_ui(self) -> None:
        container = ttk.Frame(self.root, padding=12, style="App.TFrame")
        container.pack(fill="both", expand=True)

        title = ttk.Label(container, text="PC Cleaner (by Gosteinski Dev)", style="Title.TLabel")
        title.pack(anchor="w", pady=(0, 8))

        opts = ttk.LabelFrame(container, text="Opcoes", style="Card.TLabelframe")
        opts.pack(fill="x", pady=(0, 10))

        self._create_square_checkbox(opts, "Limpar arquivos temporarios", self.clean_temp_var).pack(
            anchor="w", padx=10, pady=6
        )
        self._create_square_checkbox(opts, "Esvaziar lixeira", self.clean_recycle_var).pack(
            anchor="w", padx=10, pady=(0, 8)
        )
        self._create_square_checkbox(opts, "Limpar itens recentes", self.clean_recent_var).pack(
    anchor="w", padx=10, pady=6)
        self._create_square_checkbox(opts, "Limpar cache de shader (D3DSCache)", self.clean_shader_var).pack(
    anchor="w", padx=10, pady=(0, 8))

        actions = ttk.Frame(container, style="App.TFrame")
        actions.pack(fill="x", pady=(0, 10))

        self.analyze_btn = ttk.Button(actions, text="Analisar", command=self.on_analyze, style="Accent.TButton")
        self.analyze_btn.pack(side="left")

        self.clean_btn = ttk.Button(actions, text="Limpar", command=self.on_clean, style="Accent.TButton")
        self.clean_btn.pack(side="left", padx=8)

        self.progress = ttk.Progressbar(actions, mode="indeterminate", length=220, style="Purple.Horizontal.TProgressbar")
        self.progress.pack(side="right")

        self.summary_label = ttk.Label(container, text="Espaco estimado: 0 B", style="Text.TLabel")
        self.summary_label.pack(anchor="w", pady=(0, 8))

        self.log_box = ScrolledText(
            container,
            height=14,
            state="disabled",
            font=("Consolas", 10),
            bg=self.colors["log_bg"],
            fg=self.colors["text2"],
            insertbackground=self.colors["text2"],
            relief="flat",
            borderwidth=1,
            highlightthickness=1,
            highlightbackground=self.colors["panel_alt"],
            highlightcolor=self.colors["accent"],
        )
        self.log_box.pack(fill="both", expand=True)

    def _create_square_checkbox(self, parent: tk.Widget, text: str, variable: tk.BooleanVar) -> tk.Frame:
        row = tk.Frame(parent, bg=self.colors["panel"])

        box = tk.Canvas(
            row,
            width=16,
            height=16,
            bg=self.colors["panel"],
            highlightthickness=0,
            bd=0,
        )
        box.pack(side="left", padx=(0, 8))
        outline = box.create_rectangle(1, 1, 15, 15, outline=self.colors["muted"], width=1)
        fill = box.create_rectangle(3, 3, 13, 13, outline="", fill=self.colors["panel"])

        label = tk.Label(
            row,
            text=text,
            bg=self.colors["panel"],
            fg=self.colors["text"],
            font=("Segoe UI", 10),
        )
        label.pack(side="left")

        def redraw() -> None:
            if variable.get():
                box.itemconfig(fill, fill=self.colors["accent"])
                box.itemconfig(outline, outline=self.colors["accent"])
            else:
                box.itemconfig(fill, fill=self.colors["panel"])
                box.itemconfig(outline, outline=self.colors["muted"])

        def toggle(_event: tk.Event | None = None) -> None:
            variable.set(not variable.get())
            redraw()

        row.bind("<Button-1>", toggle)
        box.bind("<Button-1>", toggle)
        label.bind("<Button-1>", toggle)

        variable.trace_add("write", lambda *_: redraw())
        redraw()
        return row

    def _append_log(self, text: str) -> None:
        self.log_box.configure(state="normal")
        self.log_box.insert("end", text + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")
        write_log(text)

    def _set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        self.analyze_btn.configure(state=state)
        self.clean_btn.configure(state=state)

        if busy:
            self.progress.start(12)
        else:
            self.progress.stop()

    def on_analyze(self) -> None:
        if not self.clean_temp_var.get() and not self.clean_recycle_var.get() and not self.clean_recent_var.get() and not self.clean_shader_var.get():
            messagebox.showwarning("Aviso", "Selecione pelo menos uma opcao.")
            return

        self._set_busy(True)

        def worker() -> None:
            result = analyze(
                clean_temp=self.clean_temp_var.get(),
                clean_recycle=self.clean_recycle_var.get(),
                clean_recent=self.clean_recent_var.get(),
                clean_shader=self.clean_shader_var.get(),
            )

            def done() -> None:
                self._set_busy(False)
                msg = (
                    f"Analise concluida | temp: {result['temp_items']} itens, "
                    f"{format_bytes(result['temp_size'])} | lixeira: {format_bytes(result['recycle_size'])}"
                )
                self._append_log(msg)
                self.summary_label.configure(
                    text=f"Espaco estimado: {format_bytes(result['total_size'])}"
                )

            self.root.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

    def on_clean(self) -> None:
        if not self.clean_temp_var.get() and not self.clean_recycle_var.get() and not self.clean_recent_var.get() and not self.clean_shader_var.get():
            messagebox.showwarning("Aviso", "Selecione pelo menos uma opcao.")
            return

        if not messagebox.askyesno("Confirmar", "Deseja executar a limpeza agora?"):
            return

        self._set_busy(True)

        def status_cb(msg: str) -> None:
            self.root.after(0, lambda: self._append_log(msg))

        def worker() -> None:
            result = cleanup(
                 clean_temp=self.clean_temp_var.get(),
    clean_recycle=self.clean_recycle_var.get(),
    clean_recent=self.clean_recent_var.get(),
    clean_shader=self.clean_shader_var.get(),
    status_cb=status_cb,
            )

            def done() -> None:
                self._set_busy(False)
                final_msg = (
                    f"Limpeza concluida | removidos: {result['removed_items']} itens | "
                    f"liberado: {format_bytes(result['freed_bytes'])} | erros: {result['errors']}"
                )
                self._append_log(final_msg)
                self.summary_label.configure(
                    text=f"Espaco liberado: {format_bytes(result['freed_bytes'])}"
                )

            self.root.after(0, done)

        threading.Thread(target=worker, daemon=True).start()

    def run(self) -> None:
        self.root.mainloop()

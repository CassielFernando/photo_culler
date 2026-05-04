"""
Photo Culler — Interface gráfica.
Execute este arquivo diretamente: python gui.py
"""

import queue
import sys
import threading
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from culler import run_culling


def _resource(filename: str) -> Path:
    """Resolve resource path in both dev mode and PyInstaller bundle."""
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / filename
    return Path(__file__).parent / filename

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class PhotoCullerApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Photo Culler")
        self.geometry("980x680")
        self.minsize(800, 560)
        self.resizable(True, True)

        icon = _resource("icon.ico")
        if icon.exists():
            self.iconbitmap(str(icon))

        self._queue: queue.Queue = queue.Queue()
        self._running = False

        self._build_ui()
        self._poll_queue()

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main_panel()
        self._build_bottom_bar()

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(self, width=300, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        sidebar.grid_rowconfigure(20, weight=1)
        sidebar.grid_propagate(False)

        # Title
        ctk.CTkLabel(
            sidebar, text="📷 Photo Culler",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).grid(row=0, column=0, columnspan=2, padx=20, pady=(24, 4), sticky="w")
        ctk.CTkLabel(
            sidebar, text="Seleção inteligente de fotos",
            font=ctk.CTkFont(size=12), text_color="gray"
        ).grid(row=1, column=0, columnspan=2, padx=20, pady=(0, 20), sticky="w")

        # Divider
        ctk.CTkFrame(sidebar, height=1, fg_color="#3a3a3a").grid(
            row=2, column=0, columnspan=2, sticky="ew", padx=16, pady=(0, 16)
        )

        # Input folder
        ctk.CTkLabel(sidebar, text="Pasta de entrada", font=ctk.CTkFont(weight="bold")).grid(
            row=3, column=0, columnspan=2, padx=20, sticky="w"
        )
        self.input_var = ctk.StringVar()
        input_row = ctk.CTkFrame(sidebar, fg_color="transparent")
        input_row.grid(row=4, column=0, columnspan=2, padx=16, pady=(4, 12), sticky="ew")
        input_row.grid_columnconfigure(0, weight=1)
        ctk.CTkEntry(input_row, textvariable=self.input_var, placeholder_text="Selecione...").grid(
            row=0, column=0, sticky="ew", padx=(0, 6)
        )
        ctk.CTkButton(input_row, text="...", width=36, command=self._browse_input).grid(
            row=0, column=1
        )

        # Output folder
        ctk.CTkLabel(sidebar, text="Pasta de saída (opcional)", font=ctk.CTkFont(weight="bold")).grid(
            row=5, column=0, columnspan=2, padx=20, sticky="w"
        )
        self.output_var = ctk.StringVar()
        output_row = ctk.CTkFrame(sidebar, fg_color="transparent")
        output_row.grid(row=6, column=0, columnspan=2, padx=16, pady=(4, 20), sticky="ew")
        output_row.grid_columnconfigure(0, weight=1)
        ctk.CTkEntry(output_row, textvariable=self.output_var, placeholder_text="Padrão: entrada/selecionadas").grid(
            row=0, column=0, sticky="ew", padx=(0, 6)
        )
        ctk.CTkButton(output_row, text="...", width=36, command=self._browse_output).grid(
            row=0, column=1
        )

        # Similarity threshold
        self.threshold_var = ctk.IntVar(value=8)
        self._make_slider(
            sidebar, row=7,
            label="Agrupamento de similares",
            hint="Baixo = só idênticas  ·  Alto = fotos parecidas",
            variable=self.threshold_var,
            from_=0, to=20, steps=20,
        )

        # Min score
        self.score_var = ctk.DoubleVar(value=0.25)
        self._make_slider(
            sidebar, row=10,
            label="Score mínimo de qualidade",
            hint="Fotos abaixo desse score são descartadas",
            variable=self.score_var,
            from_=0.0, to=1.0, steps=100,
            fmt=".2f",
        )

        # Checkboxes
        self.copy_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            sidebar, text="Copiar fotos selecionadas", variable=self.copy_var
        ).grid(row=13, column=0, columnspan=2, padx=20, pady=(16, 6), sticky="w")

        self.keep_rejected_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            sidebar, text="Salvar também as rejeitadas", variable=self.keep_rejected_var
        ).grid(row=14, column=0, columnspan=2, padx=20, pady=(0, 24), sticky="w")

        # Spacer
        ctk.CTkFrame(sidebar, height=1, fg_color="#3a3a3a").grid(
            row=15, column=0, columnspan=2, sticky="ew", padx=16, pady=(0, 20)
        )

        # Start button
        self.start_btn = ctk.CTkButton(
            sidebar,
            text="▶  Iniciar Seleção",
            font=ctk.CTkFont(size=15, weight="bold"),
            height=48,
            command=self._start_culling,
        )
        self.start_btn.grid(row=16, column=0, columnspan=2, padx=16, pady=(0, 16), sticky="ew")

        # Stop button
        self.stop_btn = ctk.CTkButton(
            sidebar,
            text="⏹  Parar",
            fg_color="#8B0000",
            hover_color="#6B0000",
            height=36,
            command=self._stop_culling,
            state="disabled",
        )
        self.stop_btn.grid(row=17, column=0, columnspan=2, padx=16, pady=(0, 20), sticky="ew")

    def _make_slider(
        self, parent, row: int, label: str, hint: str,
        variable, from_, to, steps: int, fmt: str = "d"
    ) -> None:
        ctk.CTkLabel(parent, text=label, font=ctk.CTkFont(weight="bold")).grid(
            row=row, column=0, padx=20, pady=(0, 0), sticky="w"
        )
        val_label = ctk.CTkLabel(parent, text=f"{variable.get():{fmt}}", width=40)
        val_label.grid(row=row, column=1, padx=(0, 16), sticky="e")

        def on_slide(v):
            val = int(v) if fmt == "d" else float(v)
            variable.set(val)
            val_label.configure(text=f"{val:{fmt}}")

        ctk.CTkSlider(
            parent, from_=from_, to=to, number_of_steps=steps,
            variable=variable, command=on_slide,
        ).grid(row=row + 1, column=0, columnspan=2, padx=16, pady=(4, 2), sticky="ew")

        ctk.CTkLabel(parent, text=hint, font=ctk.CTkFont(size=11), text_color="gray").grid(
            row=row + 2, column=0, columnspan=2, padx=20, pady=(0, 12), sticky="w"
        )

    def _build_main_panel(self) -> None:
        panel = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        panel.grid(row=0, column=1, sticky="nsew", padx=0, pady=0)
        panel.grid_rowconfigure(1, weight=1)
        panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            panel, text="Log de Processamento",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=0, column=0, padx=20, pady=(20, 8), sticky="w")

        self.log_text = ctk.CTkTextbox(
            panel,
            font=ctk.CTkFont(family="Consolas", size=12),
            wrap="word",
            state="disabled",
        )
        self.log_text.grid(row=1, column=0, sticky="nsew", padx=(0, 16), pady=(0, 8))

        # Stats bar
        stats_frame = ctk.CTkFrame(panel, fg_color="transparent")
        stats_frame.grid(row=2, column=0, sticky="ew", padx=(0, 16), pady=(0, 8))
        stats_frame.grid_columnconfigure((0, 1, 2), weight=1)

        self.stat_total = self._make_stat(stats_frame, "Total", "—", col=0)
        self.stat_selected = self._make_stat(stats_frame, "Selecionadas", "—", col=1)
        self.stat_rejected = self._make_stat(stats_frame, "Rejeitadas", "—", col=2)

    def _make_stat(self, parent, label: str, value: str, col: int):
        frame = ctk.CTkFrame(parent)
        frame.grid(row=0, column=col, padx=4, sticky="ew")
        ctk.CTkLabel(frame, text=label, font=ctk.CTkFont(size=11), text_color="gray").pack(pady=(8, 0))
        val = ctk.CTkLabel(frame, text=value, font=ctk.CTkFont(size=22, weight="bold"))
        val.pack(pady=(0, 8))
        return val

    def _build_bottom_bar(self) -> None:
        bar = ctk.CTkFrame(self, height=56, corner_radius=0)
        bar.grid(row=1, column=0, columnspan=2, sticky="ew")
        bar.grid_columnconfigure(0, weight=1)
        bar.grid_propagate(False)

        self.progress_bar = ctk.CTkProgressBar(bar, height=8)
        self.progress_bar.set(0)
        self.progress_bar.grid(row=0, column=0, padx=16, pady=(10, 2), sticky="ew")

        self.status_label = ctk.CTkLabel(
            bar, text="Pronto para iniciar.",
            font=ctk.CTkFont(size=12), text_color="gray",
        )
        self.status_label.grid(row=1, column=0, padx=16, pady=(0, 6), sticky="w")

    # ── Actions ───────────────────────────────────────────────────────────────

    def _browse_input(self) -> None:
        path = filedialog.askdirectory(title="Selecione a pasta com as fotos")
        if path:
            self.input_var.set(path)

    def _browse_output(self) -> None:
        path = filedialog.askdirectory(title="Selecione a pasta de saída")
        if path:
            self.output_var.set(path)

    def _start_culling(self) -> None:
        if self._running:
            return
        if not self.input_var.get():
            messagebox.showerror("Erro", "Selecione uma pasta de entrada primeiro.")
            return

        self._running = True
        self._stop_requested = False
        self.start_btn.configure(state="disabled", text="Processando...")
        self.stop_btn.configure(state="normal")
        self.progress_bar.set(0)
        self.stat_total.configure(text="—")
        self.stat_selected.configure(text="—")
        self.stat_rejected.configure(text="—")
        self._log_clear()

        thread = threading.Thread(target=self._worker, daemon=True)
        thread.start()

    def _stop_culling(self) -> None:
        self._stop_requested = True
        self._queue.put(("log", "⏹  Parando..."))

    def _worker(self) -> None:
        try:
            report = run_culling(
                input_folder=self.input_var.get(),
                output_folder=self.output_var.get() or None,
                threshold=self.threshold_var.get(),
                min_score=self.score_var.get(),
                copy_files=self.copy_var.get(),
                keep_rejected=self.keep_rejected_var.get(),
                progress_callback=lambda cur, total, msg: self._queue.put(("progress", cur, total, msg)),
                log_callback=lambda msg: self._queue.put(("log", msg)),
            )
            self._queue.put(("done", report))
        except Exception as exc:
            self._queue.put(("error", str(exc)))

    # ── Queue / thread communication ──────────────────────────────────────────

    def _poll_queue(self) -> None:
        try:
            while True:
                msg = self._queue.get_nowait()
                kind = msg[0]
                if kind == "log":
                    self._log(msg[1])
                elif kind == "progress":
                    _, cur, total, text = msg
                    self.progress_bar.set(cur / total if total > 0 else 0)
                    self.status_label.configure(text=text)
                elif kind == "done":
                    self._on_done(msg[1])
                elif kind == "error":
                    self._on_error(msg[1])
        except queue.Empty:
            pass
        self.after(80, self._poll_queue)

    def _on_done(self, report: dict) -> None:
        self._running = False
        self.start_btn.configure(state="normal", text="▶  Iniciar Seleção")
        self.stop_btn.configure(state="disabled")
        self.progress_bar.set(1.0)
        self.status_label.configure(text="Concluído!")

        if report and "summary" in report:
            s = report["summary"]
            self.stat_total.configure(text=str(s["total"]))
            self.stat_selected.configure(text=str(s["selected"]))
            self.stat_rejected.configure(text=str(s["rejected"]))

        messagebox.showinfo(
            "Concluído!",
            f"Seleção finalizada.\n\n"
            f"Selecionadas: {report['summary']['selected']}\n"
            f"Rejeitadas: {report['summary']['rejected']}\n\n"
            f"Relatório salvo na pasta de entrada."
        )

    def _on_error(self, error: str) -> None:
        self._running = False
        self.start_btn.configure(state="normal", text="▶  Iniciar Seleção")
        self.stop_btn.configure(state="disabled")
        self.status_label.configure(text="Erro!")
        self._log(f"ERRO: {error}")
        messagebox.showerror("Erro", error)

    def _log(self, msg: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", msg + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _log_clear(self) -> None:
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")


if __name__ == "__main__":
    try:
        app = PhotoCullerApp()
        app.mainloop()
    except Exception as exc:
        import traceback
        import tkinter as tk
        from tkinter import messagebox
        _root = tk.Tk()
        _root.withdraw()
        messagebox.showerror(
            "Erro ao iniciar",
            f"{exc}\n\n{traceback.format_exc()}"
        )
        _root.destroy()

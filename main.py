
import sys
import re
import queue
import threading
import tkinter as tk

from pathlib import Path
from tkinter import ttk, filedialog, messagebox

from optimizer import run


# ============================================================
# APPLICATION CONFIGURATION
# ============================================================

APP_NAME = "Dirt Town Map Optimizer"
APP_VERSION = "1.1"

WINDOW_SIZE = "760x720"
MIN_WINDOW_SIZE = (680, 680)

DEFAULT_BATCH_SIZE = 1024

BATCH_SIZES = (
    1,
    256,
    512,
    1024,
    4096,
    16384,
    65536,
)

MAP_FILE_TYPES = [
    ("Dirt Town map", "*.toml"),
]


# ============================================================
# RESOURCE MANAGEMENT
# ============================================================

def resource_path(filename: str) -> Path:
    """Resolve resources in both Python and PyInstaller builds."""

    base_path = Path(
        getattr(
            sys,
            "_MEIPASS",
            Path(__file__).resolve().parent,
        )
    )

    return base_path / filename


# ============================================================
# APPLICATION
# ============================================================

class MapOptimizerApp(tk.Tk):

    def __init__(self):
        super().__init__()

        self.result_queue = queue.Queue()
        self.interactive_widgets = []

        self.configure_window()
        self.configure_theme()
        self.initialize_variables()
        self.build_interface()
        self.update_sculpt_options()
        self.adjust_window_size()

    # ========================================================
    # WINDOW CONFIGURATION
    # ========================================================

    def configure_window(self):
        """Configure the main application window."""

        self.title(f"{APP_NAME} v{APP_VERSION}")
        self.geometry(WINDOW_SIZE)
        self.minsize(*MIN_WINDOW_SIZE)

        icon_path = resource_path("icon.ico")

        if icon_path.is_file():
            try:
                self.iconbitmap(str(icon_path))

            except tk.TclError:
                pass

    def adjust_window_size(self):
        """Adjust window size to fit all interface elements."""

        self.update_idletasks()

        required_width = self.winfo_reqwidth()
        required_height = self.winfo_reqheight()

        width = max(760, required_width)
        height = max(720, required_height)

        self.geometry(f"{width}x{height}")
        self.minsize(required_width, required_height)

    # ========================================================
    # APPLICATION STATE
    # ========================================================

    def initialize_variables(self):
        """Initialize all interface variables."""

        self.source_path = tk.StringVar()
        self.output_path = tk.StringVar()

        self.progress_value = tk.DoubleVar(value=0)
        self.progress_text = tk.StringVar(value="0%")

        self.batch_size = tk.StringVar(
            value=str(DEFAULT_BATCH_SIZE)
        )

        self.rename_map = tk.BooleanVar(value=True)
        self.optimize_sculpt = tk.BooleanVar(value=True)
        self.experimental_sculpt = tk.BooleanVar(value=False)

        self.status = tk.StringVar(
            value="Select a source TOML map."
        )

    def configure_theme(self):
        """Configure application colors and widget styles."""

        background = "#202020"
        foreground = "#E8E8E8"
        surface = "#2B2B2B"
        border = "#404040"
        accent = "#527A9F"

        self.configure(bg=background)

        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure(
            ".",
            background=background,
            foreground=foreground,
            bordercolor=border,
            font=("Segoe UI", 10),
        )

        style.configure(
            "TFrame",
            background=background,
        )

        style.configure(
            "TLabel",
            background=background,
            foreground=foreground,
        )

        style.configure(
            "TLabelframe",
            background=background,
            bordercolor=border,
        )

        style.configure(
            "TLabelframe.Label",
            background=background,
            foreground=foreground,
        )

        style.configure(
            "TEntry",
            fieldbackground=surface,
            foreground=foreground,
            insertcolor=foreground,
            padding=5,
        )

        style.configure(
            "TCombobox",
            fieldbackground=surface,
            background=surface,
            foreground=foreground,
            arrowcolor=foreground,
            padding=5,
        )

        style.configure(
            "TCheckbutton",
            background=background,
            foreground=foreground,
            indicatorbackground=surface,
        )

        style.configure(
            "TButton",
            background=surface,
            foreground=foreground,
            padding=6,
        )

        style.map(
            "TButton",
            background=[
                ("disabled", "#252525"),
                ("pressed", "#404040"),
                ("active", "#353535"),
            ],
            foreground=[
                ("disabled", "#707070"),
            ],
        )

        style.map(
            "TCheckbutton",
            background=[
                ("active", background),
            ],
            indicatorbackground=[
                ("selected", accent),
            ],
        )

        style.configure(
            "Horizontal.TProgressbar",
            background=accent,
            troughcolor=surface,
            bordercolor=border,
            lightcolor=accent,
            darkcolor=accent,
        )

        style.configure(
            "Accent.TButton",
            background=accent,
            foreground="#FFFFFF",
            font=("Segoe UI", 10, "bold"),
            padding=8,
        )

        style.map(
            "Accent.TButton",
            background=[
                ("disabled", "#303030"),
                ("pressed", "#3D5E7D"),
                ("active", "#638DB5"),
            ],
        )

        style.configure(
            "Optimizer.Horizontal.TProgressbar",
            background=accent,
            troughcolor=surface,
            bordercolor=border,
            lightcolor=accent,
            darkcolor=accent,
            thickness=12,
            borderwidth=0,
        )

        self.option_add("*TCombobox*Listbox.background", surface)
        self.option_add("*TCombobox*Listbox.foreground", foreground)
        self.option_add("*TCombobox*Listbox.selectBackground", accent)

    # ========================================================
    # INTERFACE
    # ========================================================

    def build_interface(self):
        """Construct the application interface."""

        self.main_frame = ttk.Frame(
            self,
            padding=20,
        )

        self.main_frame.pack(
            fill="both",
            expand=True,
        )

        self.main_frame.columnconfigure(
            0,
            weight=1,
        )

        self.build_header()
        self.build_file_section()
        self.build_settings_section()
        self.build_action_section()
        self.build_results_section()

    # --------------------------------------------------------
    # Header
    # --------------------------------------------------------

    def build_header(self):
        header = ttk.Frame(self.main_frame)

        header.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 15),
        )

        ttk.Label(
            header,
            text=APP_NAME,
            font=("Segoe UI", 18, "bold"),
        ).pack(anchor="w")

        ttk.Label(
            header,
            text=f"Non-destructive TOML optimization | v{APP_VERSION}",
            font=("Segoe UI", 9),
        ).pack(anchor="w")

    # --------------------------------------------------------
    # Map files
    # --------------------------------------------------------

    def build_file_section(self):
        frame = ttk.LabelFrame(
            self.main_frame,
            text="Map files",
            padding=12,
        )

        frame.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        frame.columnconfigure(0, weight=1)

        self.create_file_field(
            parent=frame,
            row=0,
            label="Source map",
            variable=self.source_path,
            command=self.choose_source,
        )

        self.create_file_field(
            parent=frame,
            row=2,
            label="Output TOML",
            variable=self.output_path,
            command=self.choose_output,
        )

    def create_file_field(
        self,
        parent,
        row,
        label,
        variable,
        command,
    ):
        """Create a reusable file selection field."""

        ttk.Label(
            parent,
            text=label,
        ).grid(
            row=row,
            column=0,
            sticky="w",
        )

        entry = ttk.Entry(
            parent,
            textvariable=variable,
        )

        entry.grid(
            row=row + 1,
            column=0,
            sticky="ew",
            pady=(4, 8),
        )

        button = ttk.Button(
            parent,
            text="Browse...",
            command=command,
        )

        button.grid(
            row=row + 1,
            column=1,
            padx=(8, 0),
            pady=(4, 8),
        )

        self.interactive_widgets.extend(
            [entry, button]
        )

    # --------------------------------------------------------
    # Optimization settings
    # --------------------------------------------------------

    def build_settings_section(self):
        frame = ttk.LabelFrame(
            self.main_frame,
            text="Optimization settings",
            padding=12,
        )

        frame.grid(
            row=2,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        frame.columnconfigure(1, weight=1)

        ttk.Label(
            frame,
            text="Points / batch:",
        ).grid(
            row=0,
            column=0,
            sticky="w",
        )

        self.batch_combobox = ttk.Combobox(
            frame,
            textvariable=self.batch_size,
            values=[str(size) for size in BATCH_SIZES],
            width=12,
        )

        self.batch_combobox.grid(
            row=0,
            column=1,
            sticky="w",
            padx=(10, 0),
        )

        self.rename_checkbox = ttk.Checkbutton(
            frame,
            text="Match map name to output filename",
            variable=self.rename_map,
        )

        self.rename_checkbox.grid(
            row=1,
            column=0,
            columnspan=2,
            sticky="w",
            pady=(10, 2),
        )

        self.sculpt_checkbox = ttk.Checkbutton(
            frame,
            text="Optimize sculpt strokes",
            variable=self.optimize_sculpt,
            command=self.update_sculpt_options,
        )

        self.sculpt_checkbox.grid(
            row=2,
            column=0,
            columnspan=2,
            sticky="w",
            pady=2,
        )

        self.experimental_checkbox = ttk.Checkbutton(
            frame,
            text="Experimental: merge different per-point strengths",
            variable=self.experimental_sculpt,
        )

        self.experimental_checkbox.grid(
            row=3,
            column=0,
            columnspan=2,
            sticky="w",
            padx=(20, 0),
            pady=2,
        )

        self.interactive_widgets.extend([
            self.batch_combobox,
            self.rename_checkbox,
            self.sculpt_checkbox,
            self.experimental_checkbox,
        ])

    # --------------------------------------------------------
    # Optimization controls
    # --------------------------------------------------------

    def build_action_section(self):
        frame = ttk.Frame(self.main_frame)

        frame.grid(
            row=3,
            column=0,
            sticky="ew",
            pady=(0, 10),
        )

        frame.columnconfigure(0, weight=1)

        # Optimize button
        self.optimize_button = ttk.Button(
            frame,
            text="Optimize map",
            command=self.start_optimization,
            style="Accent.TButton",
        )

        self.optimize_button.grid(
            row=0,
            column=0,
            sticky="ew",
            ipady=5,
        )

        # Progress bar
        self.progress_bar = ttk.Progressbar(
            frame,
            orient="horizontal",
            mode="determinate",
            maximum=100,
            variable=self.progress_value,
            style="Optimizer.Horizontal.TProgressbar",
        )

        self.progress_bar.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(10, 0),
        )

        # Progress percentage
        self.progress_label = ttk.Label(
            frame,
            textvariable=self.progress_text,
            anchor="e",
        )

        self.progress_label.grid(
            row=2,
            column=0,
            sticky="e",
            pady=(2, 0),
        )

        self.interactive_widgets.append(
            self.optimize_button
        )

    # --------------------------------------------------------
    # Results
    # --------------------------------------------------------

    def build_results_section(self):
        frame = ttk.LabelFrame(
            self.main_frame,
            text="Results",
            padding=12,
        )

        frame.grid(
            row=4,
            column=0,
            sticky="nsew",
        )

        self.main_frame.rowconfigure(
            4,
            weight=1,
        )

        ttk.Label(
            frame,
            textvariable=self.status,
            justify="left",
            wraplength=640,
        ).pack(
            anchor="nw",
            fill="both",
            expand=True,
        )

    # ========================================================
    # FILE SELECTION
    # ========================================================

    def choose_source(self):
        """Select a source map and generate an output filename."""

        filename = filedialog.askopenfilename(
            parent=self,
            title="Select source map",
            filetypes=MAP_FILE_TYPES,
        )

        if not filename:
            return

        self.source_path.set(filename)

        source = Path(filename)

        safe_name = re.sub(
            r"[^a-z0-9_]",
            "_",
            source.stem.lower(),
        )

        output = source.with_name(
            f"{safe_name}_optimized.toml"
        )

        self.output_path.set(str(output))

    def choose_output(self):
        """Select the destination TOML file."""

        filename = filedialog.asksaveasfilename(
            parent=self,
            title="Save optimized map",
            defaultextension=".toml",
            filetypes=MAP_FILE_TYPES,
        )

        if filename:
            self.output_path.set(filename)

    # ========================================================
    # INTERFACE STATE
    # ========================================================

    def update_sculpt_options(self):
        """Enable experimental settings only when sculpt is enabled."""

        if self.optimize_sculpt.get():
            self.experimental_checkbox.configure(
                state="normal"
            )

        else:
            self.experimental_sculpt.set(False)

            self.experimental_checkbox.configure(
                state="disabled"
            )

    def set_busy(self, busy: bool):
        """Enable or disable interface controls."""

        state = "disabled" if busy else "normal"

        for widget in self.interactive_widgets:
            widget.configure(state=state)

        if busy:
            self.progress_value.set(0)
            self.progress_text.set("0%")

        else:
            self.update_sculpt_options()

    # ========================================================
    # INPUT VALIDATION
    # ========================================================

    def validate_inputs(self):
        """Validate paths and collect optimizer arguments."""

        source = self.source_path.get().strip()
        output = self.output_path.get().strip()

        if not source or not output:
            raise ValueError(
                "Select both source and output files."
            )

        source = Path(source)
        output = Path(output)

        if not source.is_file():
            raise ValueError(
                "The source map does not exist."
            )

        if source.suffix.lower() != ".toml":
            raise ValueError(
                "The source map must be a TOML file."
            )

        if output.suffix.lower() != ".toml":
            raise ValueError(
                "The output file must use the .toml extension."
            )

        if source.resolve() == output.resolve():
            raise ValueError(
                "Source and output files must be different."
            )

        if output.exists() and source.samefile(output):
            raise ValueError(
                "Source and output refer to the same file."
            )

        try:
            batch_size = int(self.batch_size.get())

        except ValueError:
            raise ValueError(
                "Batch size must be an integer."
            ) from None

        if not 1 <= batch_size <= 65536:
            raise ValueError(
                "Batch size must be between 1 and 65536."
            )

        return (
            str(source),
            str(output),
            batch_size,
            self.rename_map.get(),
            self.optimize_sculpt.get(),
            self.experimental_sculpt.get(),
        )

    # ========================================================
    # OPTIMIZATION
    # ========================================================

    def start_optimization(self):
        """Validate settings and start a background worker."""

        try:
            arguments = self.validate_inputs()

        except (ValueError, OSError) as error:
            messagebox.showerror(
                "Invalid settings",
                str(error),
                parent=self,
            )

            return

        if Path(arguments[1]).exists():
            confirmed = messagebox.askyesno(
                "Replace output file",
                "The output file already exists.\n\n"
                "Do you want to replace it?",
                parent=self,
            )

            if not confirmed:
                return

        if self.optimize_sculpt.get():
            if self.experimental_sculpt.get():

                confirmed = messagebox.askyesno(
                    "Experimental sculpt batching",
                    (
                        "Different stroke strengths will be merged "
                        "using individual per-point values.\n\n"
                        "In-game equivalence has not been verified.\n\n"
                        "Continue?"
                    ),
                    parent=self,
                )

                if not confirmed:
                    return

        self.set_busy(True)

        self.status.set(
            "Optimizing map and validating point order..."
        )

        worker = threading.Thread(
            target=self.optimization_worker,
            args=(arguments,),
            daemon=True,
        )

        worker.start()

        self.after(
            100,
            self.poll_results,
        )

    def optimization_worker(self, arguments):
        """Run optimization outside the main UI thread."""

        def on_progress(percent, stage):
            self.result_queue.put(
                ("progress", (percent, stage))
            )

        try:
            result = run(
                *arguments,
                progress_callback=on_progress,
            )

            self.result_queue.put(
                ("success", result)
            )

        except Exception as error:
            self.result_queue.put(
                ("error", str(error))
            )

    def poll_results(self):
        """Process messages from the optimization worker."""

        while True:
            try:
                event, payload = self.result_queue.get_nowait()

            except queue.Empty:
                break

            if event == "progress":

                percent, stage = payload

                percent = max(
                    0.0,
                    min(100.0, percent),
                )

                self.progress_value.set(percent)
                self.progress_text.set(f"{percent:.0f}%")
                self.status.set(stage)

            elif event == "success":

                self.progress_value.set(100)
                self.progress_text.set("100%")

                self.set_busy(False)
                self.show_results(payload)

                return

            elif event == "error":

                self.set_busy(False)
                self.show_error(payload)

                return

        self.after(
            50,
            self.poll_results,
        )

    # ========================================================
    # RESULT HANDLING
    # ========================================================

    def show_results(self, result):
        """Display optimization statistics."""

        self.progress_bar.configure(
            mode="determinate",
            value=100,
        )

        original_mb = result.old_bytes / 1_000_000
        optimized_mb = result.new_bytes / 1_000_000

        statistics = (
            f"Paint strokes: "
            f"{result.old_paint:,} → {result.new_paint:,}\n"

            f"Paint points: "
            f"{result.points:,} (preserved)\n"

            f"Sculpt strokes: "
            f"{result.old_sculpt:,} → {result.new_sculpt:,}\n"

            f"Sculpt points: "
            f"{result.sculpt_points:,} (preserved)\n"

            f"File size: "
            f"{original_mb:.3f} → {optimized_mb:.3f} MB\n"

            f"Space saved: {result.saved:.2f}%"
        )

        self.status.set(statistics)

        messagebox.showinfo(
            "Optimization complete",
            "Optimized map saved successfully.\n"
            "The source file remains unchanged.",
            parent=self,
        )

    def show_error(self, error):
        """Display an optimization error."""

        self.progress_text.set("Failed")

        self.status.set(
            f"Optimization failed: {error}"
        )

        messagebox.showerror(
            "Optimization failed",
            error,
            parent=self,
        )


# ============================================================
# ENTRY POINT
# ============================================================

def main():
    app = MapOptimizerApp()
    app.mainloop()


if __name__ == "__main__":
    main()

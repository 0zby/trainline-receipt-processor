"""Desktop entry point for the Trainline receipt processor."""
import os
import subprocess
import sys
import tkinter as tk
from decimal import Decimal
from filecmp import cmp
from pathlib import Path
from shutil import copyfileobj, copystat
from tkinter import filedialog, messagebox, ttk

from receipts_program.pdf_reader import extract_departure_date, extract_text, extract_total


def process_pdf(pdf: Path, output: Path) -> tuple[str, str, Decimal | None]:
    text = extract_text(str(pdf))
    total = extract_total(text)
    departure = extract_departure_date(text)
    if total is None or not departure:
        missing = []
        if total is None:
            missing.append("total")
        if not departure:
            missing.append("departure date")
        return "Review", "Could not read " + " or ".join(missing), None

    stem = f"Train ticket - {pdf.parent.name} ({departure}) - {total:.2f}"
    number = 1
    while True:
        suffix = "" if number == 1 else f" ({number})"
        target = output / f"{stem}{suffix}.pdf"
        try:
            destination = target.open("xb")  # Never overwrite an existing file.
        except FileExistsError:
            if target.is_file() and cmp(pdf, target, shallow=False):
                return "Already present", target.name, None
            number += 1
            continue
        try:
            with destination, pdf.open("rb") as source:
                copyfileobj(source, destination)
            copystat(pdf, target)
        except OSError:
            target.unlink(missing_ok=True)
            raise
        return "Copied", target.name, total


class ReceiptApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.folder = None
        self.busy = False
        root.title("Trainline receipt processor")
        root.geometry("940x540")
        root.minsize(740, 440)
        root.protocol("WM_DELETE_WINDOW", self.close)
        frame = ttk.Frame(root, padding=20)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(5, weight=1)

        ttk.Label(frame, text="Trainline receipts", font=("Segoe UI", 18, "bold")).grid(
            row=0, column=0, sticky="w")
        ttk.Label(frame, text="Choose a folder named after the traveller. Originals stay in place.").grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(4, 14))
        self.path = tk.StringVar()
        entry = ttk.Entry(frame, textvariable=self.path, state="readonly")
        entry.grid(row=2, column=0, sticky="ew", padx=(0, 8))
        self.browse = ttk.Button(frame, text="Choose folder…", command=self.choose)
        self.browse.grid(row=2, column=1, sticky="ew")
        self.info = tk.StringVar(value="Renamed copies will go into an output subfolder.")
        ttk.Label(frame, textvariable=self.info).grid(
            row=3, column=0, columnspan=2, sticky="w", pady=10)
        self.bar = ttk.Progressbar(frame)
        self.bar.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        table = ttk.Frame(frame)
        table.grid(row=5, column=0, columnspan=2, sticky="nsew")
        table.columnconfigure(0, weight=1)
        table.rowconfigure(0, weight=1)
        self.rows = ttk.Treeview(table, columns=("PDF", "Status", "Output or reason"),
                                 show="headings", height=8)
        for column, width in zip(self.rows["columns"], (220, 145, 460)):
            self.rows.heading(column, text=column, anchor="w")
            self.rows.column(column, width=width, minwidth=width, anchor="w")
        self.rows.tag_configure("Review", foreground="#a33916")
        self.rows.tag_configure("Copied", foreground="#126044")
        self.rows.grid(row=0, column=0, sticky="nsew")
        vertical = ttk.Scrollbar(table, command=self.rows.yview)
        horizontal = ttk.Scrollbar(table, orient="horizontal", command=self.rows.xview)
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        self.rows.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)

        self.summary = tk.StringVar(value="Ready")
        ttk.Label(frame, textvariable=self.summary).grid(
            row=6, column=0, columnspan=2, sticky="w", pady=12)
        self.open_button = ttk.Button(frame, text="Open output folder", state="disabled",
                                      command=self.open_output)
        self.open_button.grid(row=7, column=0, sticky="w")
        self.run = ttk.Button(frame, text="Process receipts", state="disabled", command=self.start)
        self.run.grid(row=7, column=1, sticky="e")

    def choose(self):
        selected = filedialog.askdirectory(parent=self.root, title="Choose the traveller’s folder",
                                           mustexist=True)
        if not selected:
            return
        folder = Path(selected)
        if not folder.name:
            messagebox.showwarning("Choose a named folder", "Select a traveller’s folder inside the drive.")
            return
        self.folder = folder
        self.path.set(str(folder))
        self.rows.delete(*self.rows.get_children())
        self.bar["value"] = 0
        self.info.set(f"Traveller: {folder.name}     •     Copies saved in: output")
        self.summary.set("Ready")
        self.run.configure(state="normal")
        self.open_button.configure(state="normal" if (folder / "output").is_dir() else "disabled")

    def start(self):
        self.rows.delete(*self.rows.get_children())
        self.bar["value"] = 0
        try:
            self.files = sorted(p for p in self.folder.iterdir()
                                if p.suffix.lower() == ".pdf" and p.is_file())
            if not self.files:
                self.summary.set("No PDF files found directly inside this folder.")
                return
            self.output = self.folder / "output"
            self.output.mkdir(exist_ok=True)
        except OSError as exc:
            self.summary.set("Could not access the folder.")
            messagebox.showerror("Folder error", str(exc))
            return
        self.busy = True
        for button in (self.browse, self.run, self.open_button):
            button.configure(state="disabled")
        self.bar["maximum"] = len(self.files)
        self.index = self.copied = self.duplicates = self.review = 0
        self.amount = Decimal("0.00")
        self.summary.set(f"Processing {len(self.files)} PDF files…")
        self.root.after(10, self.next_pdf)

    def next_pdf(self):
        pdf = self.files[self.index]
        try:
            status, detail, amount = process_pdf(pdf, self.output)
        except Exception as exc:  # One damaged receipt must not stop the remaining files.
            status, detail, amount = "Review", str(exc) or type(exc).__name__, None
        if status == "Copied":
            self.copied += 1
            self.amount += amount
        elif status == "Already present":
            self.duplicates += 1
        else:
            self.review += 1
        row = self.rows.insert("", "end", values=(pdf.name, status, detail), tags=(status,))
        self.rows.see(row)
        self.index += 1
        self.bar["value"] = self.index
        self.summary.set(f"{self.index}/{len(self.files)}    •    Copied: {self.copied}    •    "
                         f"Already present: {self.duplicates}    •    Review: {self.review}    •    "
                         f"New copies: £{self.amount:,.2f}")
        if self.index < len(self.files):
            self.root.after(10, self.next_pdf)
        else:
            self.busy = False
            for button in (self.browse, self.run, self.open_button):
                button.configure(state="normal")

    def open_output(self):
        output = self.folder / "output"
        try:
            if sys.platform == "win32":
                os.startfile(str(output))
            else:
                subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(output)])
        except OSError as exc:
            messagebox.showerror("Could not open output", str(exc))

    def close(self):
        if not self.busy or messagebox.askyesno("Stop processing?", "Keep completed copies and exit?"):
            self.root.destroy()


def main() -> None:
    root = tk.Tk()
    ReceiptApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

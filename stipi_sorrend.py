import tkinter as tk
from tkinter import ttk, messagebox
import json
from datetime import datetime
from pathlib import Path

class StipiQueueApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Stipi Queue")
        self.build_styles()

        # Window background and layout
        root.configure(bg="#1e1e1e")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(1, weight=1)

        # --- Top input row ---
        self.entry = ttk.Entry(root, width=20)
        self.entry.grid(row=0, column=0, padx=4, pady=4, sticky="ew")
        self.entry.focus()

        self.add_btn = ttk.Button(root, text="Hozzáad", command=self.add_name)
        self.add_btn.grid(row=0, column=1, padx=(0, 4), pady=4)

        # --- Listbox (with dark styling) ---
        self.listbox = tk.Listbox(
            root,
            height=12,
            bg="#2a2a2a",
            fg="white",
            selectbackground="#444444",
            selectforeground="white",
            relief="flat",
            highlightthickness=0,
            activestyle="dotbox",
            exportselection=False,
        )
        self.listbox.grid(row=1, column=0, columnspan=2, padx=4, pady=(0, 4), sticky="nsew")

        # --- Score row: "Jelenlegi állás:  [ ]  -  [ ]" ---
        score_frame = ttk.Frame(root)
        score_frame.grid(row=2, column=0, columnspan=2, padx=4, pady=(0, 4), sticky="ew")

        self.score_label = ttk.Label(score_frame, text="Jelenlegi állás:")
        self.score_label.grid(row=0, column=0, padx=(0, 6))

        vcmd = (root.register(self._validate_score), "%P")

        self.score_a = ttk.Entry(score_frame, width=5, validate="key", validatecommand=vcmd)
        self.score_a.insert(0, "0")
        self.score_a.grid(row=0, column=1)

        self.score_sep = ttk.Label(score_frame, text="-")
        self.score_sep.grid(row=0, column=2, padx=6)

        self.score_b = ttk.Entry(score_frame, width=5, validate="key", validatecommand=vcmd)
        self.score_b.insert(0, "0")
        self.score_b.grid(row=0, column=3)

        # --- Action buttons ---
        self.remove_btn = ttk.Button(root, text="Játékos törlés", command=self.remove_selected)
        self.remove_btn.grid(row=3, column=0, padx=4, pady=(0, 4), sticky="w")

        self.clear_btn = ttk.Button(root, text="Összes törlés", command=self.clear_all)
        self.clear_btn.grid(row=3, column=1, padx=(0, 4), pady=(0, 4), sticky="e")

        # Remove Bottom (0. index törlése)
        self.remove_bottom_btn = ttk.Button(root, text="Legelső törlés", command=self.remove_bottom)
        self.remove_bottom_btn.grid(row=4, column=0, columnspan=2, padx=4, pady=(0, 4), sticky="ew")

        # Másolás vágólapra
        self.copy_btn = ttk.Button(root, text="Másolás", command=self.copy_to_clipboard)
        self.copy_btn.grid(row=5, column=0, columnspan=2, padx=4, pady=(0, 4), sticky="ew")

        # Mentés JSON-ba (külön gomb, a Másolás nem ment automatikusan)
        self.save_btn = ttk.Button(root, text="Mentés JSON-ba", command=self.save_current_state_to_json)
        self.save_btn.grid(row=6, column=0, columnspan=2, padx=4, pady=(0, 4), sticky="ew")

        # --- Status / counter ---
        self.status_var = tk.StringVar(value="0 játékos a sorban")
        self.status_lbl = ttk.Label(root, textvariable=self.status_var)
        self.status_lbl.grid(row=7, column=0, columnspan=2, padx=4, pady=(0, 4), sticky="ew")

        # --- Key bindings ---
        self.root.bind("<Return>", lambda e: self.add_name())
        self.root.bind("<Delete>", lambda e: self.remove_selected())
        self.root.bind("<Control-l>", lambda e: self.clear_all())
        self.listbox.bind("<Double-Button-1>", lambda e: self.remove_selected())

        # Context menu (right-click)
        self.menu = tk.Menu(root, tearoff=0, bg="#2a2a2a", fg="white",
                            activebackground="#3a3a3a", activeforeground="white")
        self.menu.add_command(label="Játékos törlés", command=self.remove_selected)
        self.menu.add_command(label="Legelső törlés", command=self.remove_bottom)
        self.menu.add_command(label="Összes törlés", command=self.clear_all)
        self.menu.add_command(label="Másolás", command=self.copy_to_clipboard)
        self.menu.add_command(label="Mentés JSON-ba", command=self.save_current_state_to_json)
        self.listbox.bind("<Button-3>", self._show_context_menu)  # Windows/Linux
        self.listbox.bind("<Button-2>", self._show_context_menu)  # macOS

        self.update_status()

    def build_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TButton", background="#333333", foreground="white", padding=4, relief="flat")
        style.map("TButton", background=[("active", "#555555")])
        style.configure("TLabel", background="#1e1e1e", foreground="white")
        style.configure("TEntry", fieldbackground="#2a2a2a", foreground="white")

    # allow only digits (or empty)
    def _validate_score(self, proposed: str) -> bool:
        return proposed.isdigit() or proposed == ""

    def add_name(self):
        name = self.entry.get().strip()
        if not name:
            return
        if self.listbox.size() > 0:
            last_name = self.listbox.get(self.listbox.size() - 1).strip()
            if last_name.lower() == name.lower():
                messagebox.showwarning("Szabály!", "Nem lehet kétszer egymás után ugyanaz a név.")
                return
        self.listbox.insert(tk.END, name)
        self.entry.delete(0, tk.END)
        self.update_status()

    def remove_selected(self):
        sel = self.listbox.curselection()
        if not sel:
            if self.listbox.size() == 0:
                messagebox.showinfo("Üres", "Nincs mit törölni.")
                return
            idx = self.listbox.size() - 1
        else:
            idx = sel[0]
        self.listbox.delete(idx)
        self.update_status()

    def remove_bottom(self):
        if self.listbox.size() == 0:
            messagebox.showinfo("Üres", "Nincs mit törölni.")
            return
        self.listbox.delete(0)
        self.update_status()

    def clear_all(self):
        if self.listbox.size() == 0:
            return
        if messagebox.askyesno("Megerősítés", "Törlöd az egész sort?"):
            self.listbox.delete(0, tk.END)
            self.update_status()

    def _gather_state(self):
        """Összegyűjti a mentendő állapotot egy dict-be."""
        items = list(self.listbox.get(0, tk.END))
        score_a = self.score_a.get().strip() or "0"  # Főni
        score_b = self.score_b.get().strip() or "0"  # Nézők
        count = len(items)
        timestamp = datetime.now().isoformat(timespec="seconds")
        return {
            "timestamp": timestamp,
            "score": {"Főni": int(score_a), "Nézők": int(score_b)},
            "count": count,
            "queue": items,
        }

    def save_current_state_to_json(self):
        """Aktuális állás és névsor mentése stipi_state.json fájlba (appendelve)."""
        state = self._gather_state()
        path = Path("stipi_state.json")
        try:
            if path.exists():
                with path.open("r", encoding="utf-8") as f:
                    data = json.load(f)
                if not isinstance(data, list):
                    data = [data]
                data.append(state)
            else:
                data = [state]

            with path.open("w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            messagebox.showinfo("Mentve", f"Állapot elmentve ide: {path.resolve()}")
        except Exception as e:
            messagebox.showerror("Hiba", f"Nem sikerült menteni: {e}")

def copy_to_clipboard(self):
    """Másolja a listát vágólapra: (opcionális) állás + sorban lévők száma + sorrend.
       Üres lista esetén is másol. 0-0 állásnál az állás sort nem írja ki."""
    items = self.listbox.get(0, tk.END)
    sa_raw = self.score_a.get().strip()
    sb_raw = self.score_b.get().strip()
    sa = int(sa_raw) if sa_raw.isdigit() else 0  # Főni
    sb = int(sb_raw) if sb_raw.isdigit() else 0  # Nézők
    count = self.listbox.size()

    # sorban lévők száma
    count_line = f"Jelenleg {count} játékos van a sorban.\n"

    # sorrend
    if count > 0:
        order_line = f"A sorrend a következő: {', '.join(items)}\n"
    else:
        order_line = "A lista üres.\n"

    # állás (csak ha nem 0-0)
    score_line = f"Jelenlegi állás: Főni: {sa} - Nézők: {sb}\n" if not (sa == 0 and sb == 0) else ""

    text = count_line + order_line + score_line

    self.root.clipboard_clear()
    self.root.clipboard_append(text)
    self.root.update()
    messagebox.showinfo("Másolva", "Szöveg a vágólapra került.")

    def update_status(self):
        self.status_var.set(f"{self.listbox.size()} játékos a sorban")

    def _show_context_menu(self, event):
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()


if __name__ == "__main__":
    root = tk.Tk()
    app = StipiQueueApp(root)
    root.minsize(140, 420)
    root.mainloop()
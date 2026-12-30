"""Slim the left rail and give the AI chat all the free space in the right rail.

Run from the repo root:   python rearrange_layout.py
 - removes the Run & Monitor, Results & Analysis and Utilities sections from the left rail
   (the project tree now fills the rail)
 - the AI chat card grows to fill the right rail; PPA Analysis and Reports sit below it
A backup is saved once as app.py.bak3. Safe to run again.
"""
from pathlib import Path

app = Path("openroad_gui/app.py")
src = app.read_text(encoding="utf-8")
if not app.with_suffix(".py.bak3").exists():
    app.with_suffix(".py.bak3").write_text(src, encoding="utf-8")


def cut(text, start, end, replacement=""):
    """Replace everything from `start` up to (not including) `end`."""
    i = text.find(start)
    if i < 0:
        return text
    return text[:i] + replacement + text[text.index(end, i):]


def swap(text, old, new):
    return text.replace(old, new, 1) if old in text else text


# ---- left rail: only the project tree is left, and it uses the full height
src = cut(src, "        def add_section(title, items, primary_first=False):\n",
          "        # Project tree (existing widget")
src = cut(src, "        # 5.4 Run & Monitor\n",
          '        ttk.Frame(inner, style="Sidebar.TFrame", height=12).pack()')
src = swap(src, 'tree_holder.pack(fill="x", padx=10, pady=(10, 4))',
           'tree_holder.pack(fill="both", expand=True, padx=10, pady=(10, 4))')
src = swap(src, '        canvas.bind("<Configure>", lambda e: canvas.itemconfig(window, width=e.width))\n',
           '        def fit_window(event) -> None:\n'
           '            # stretch the content to the rail so the tree can use the free height\n'
           '            canvas.itemconfig(window, width=event.width,\n'
           '                              height=max(event.height, inner.winfo_reqheight()))\n\n'
           '        canvas.bind("<Configure>", fit_window)\n')

# the handlers that only the removed buttons used
for name, following in (("_focus_logs", "_show_reports"), ("_show_reports", "_show_layout_viewer"),
                        ("_show_layout_viewer", "_show_timing_analysis"),
                        ("_show_timing_analysis", "_show_power_analysis"),
                        ("_show_power_analysis", "_show_drc_lvs")):
    src = cut(src, f"    def {name}(self)", f"    def {following}(self)")
src = cut(src, "    def _open_tcl_console(self)", "    def _show_home(self)")

# ---- right rail: the chat takes the free height, PPA Analysis and Reports stay at the bottom
src = swap(src, '        canvas.bind("<Configure>", lambda e: canvas.itemconfig(canvas_window, width=e.width))\n',
           '        def fit_window(event) -> None:\n'
           '            canvas.itemconfig(canvas_window, width=event.width,\n'
           '                              height=max(event.height, scrollable_frame.winfo_reqheight()))\n\n'
           '        canvas.bind("<Configure>", fit_window)\n')
src = swap(src, "        scrollable_frame.columnconfigure(0, weight=1)\n",
           "        scrollable_frame.columnconfigure(0, weight=1)\n"
           "        scrollable_frame.rowconfigure(0, weight=1)  # the AI chat row takes the free height\n")
src = swap(src, 'self.ai_frame.grid(row=0, column=0, sticky="ew", padx=6, pady=(6, 4))',
           'self.ai_frame.grid(row=0, column=0, sticky="nsew", padx=6, pady=(6, 4))')
src = src.replace("tk.Text(chat_box, height=18,", "tk.Text(chat_box, height=10,")  # minimum; it grows

app.write_text(src, encoding="utf-8")
print("Left rail slimmed, AI chat enlarged")

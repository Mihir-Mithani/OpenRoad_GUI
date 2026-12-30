"""Remove the Optimization Suggestions card and the Design Inputs / Flow Configuration sidebar
sections from openroad_gui/app.py.  Run from the repo root:   python remove_panels.py
A backup is saved once as app.py.bak2. Safe to run again."""
from pathlib import Path

app = Path("openroad_gui/app.py")
src = app.read_text(encoding="utf-8")
if not app.with_suffix(".py.bak2").exists():
    app.with_suffix(".py.bak2").write_text(src, encoding="utf-8")


def cut(text, start, end, keep_end=True, replacement=""):
    """Replace text from `start` up to (not including) `end` with `replacement`."""
    i = text.find(start)
    if i < 0:
        return text
    j = text.index(end, i)
    return text[:i] + replacement + (text[j:] if keep_end else text[j + len(end):])


# 1. right panel: Optimization Suggestions card
src = cut(src, "        # 3. Optimization Suggestions\n", "        # 4. Reports\n")
src = src.replace("        # 4. Reports\n", "        # 3. Reports\n").replace(
    "self.reports_frame.grid(row=3,", "self.reports_frame.grid(row=2,")
src = cut(src, "    def _build_optimization_suggestions(self)", "    def _build_reports_panel")
src = cut(src, "    def _apply_optimization(self)", "    def _find_latest_report")

# 2. left sidebar: Design Inputs and Flow Configuration sections
src = cut(src, "        # 5.2 Design Inputs\n", "        # 5.4 Run & Monitor\n")
src = cut(src, "    # ===== PLACEHOLDER HANDLERS FOR NEW UI NAVIGATION =====\n", "    def _focus_logs",
          replacement="    # ===== SIDEBAR NAVIGATION HANDLERS =====\n")

app.write_text(src, encoding="utf-8")
print("Removed: Optimization Suggestions card, Design Inputs and Flow Configuration sidebar sections")

# -*- coding: utf-8 -*-
"""
Function plotter - supports zoom (mouse wheel), click-to-show coordinates,
and multi-function overlay on the same axes.
Compatible with PyQt5.
"""

import numpy as np
from matplotlib.figure import Figure
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas


class FunctionPlotter:
    def __init__(self):
        self.figure = Figure(figsize=(6, 5))
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setMinimumSize(400, 400)

        self.ax = self.figure.add_subplot(111)
        self._xdata = None
        self._ydata = None

        # color cycle for overlay curves
        self._color_cycle = [
            "#00aaff", "#ff6600", "#33cc33", "#cc33cc",
            "#ffcc00", "#ff3366", "#00cc99", "#9966ff",
        ]
        self._color_index = 0
        self._plotted_lines = []  # store (line_obj, x_data, y_data)

        # text annotation for click coordinates
        self.annot = self.ax.annotate(
            "", xy=(0, 0), xytext=(15, 15), textcoords="offset points",
            bbox=dict(boxstyle="round,pad=0.3", fc="#ffffcc", ec="#888888", alpha=0.9),
            arrowprops=dict(arrowstyle="->", color="#444444"),
        )
        self.annot.set_visible(False)

        self._click_marker = None

        self._connect_events()

    def get_canvas(self):
        return self.canvas

    # ---- event wiring ----
    def _connect_events(self):
        self.canvas.mpl_connect("scroll_event", self._on_scroll)
        self.canvas.mpl_connect("button_press_event", self._on_click)

    def _on_scroll(self, event):
        """Mouse wheel zoom centered on cursor position."""
        if event.xdata is None or event.ydata is None:
            return
        if event.step == 0:
            return

        base_scale = 1.15
        scale = base_scale if event.step > 0 else (1.0 / base_scale)

        xlim = self.ax.get_xlim()
        ylim = self.ax.get_ylim()
        nx0 = event.xdata - (event.xdata - xlim[0]) * scale
        nx1 = event.xdata + (xlim[1] - event.xdata) * scale
        ny0 = event.ydata - (event.ydata - ylim[0]) * scale
        ny1 = event.ydata + (ylim[1] - event.ydata) * scale

        self.ax.set_xlim(nx0, nx1)
        self.ax.set_ylim(ny0, ny1)
        self.canvas.draw_idle()

    def _on_click(self, event):
        """Click on the curve to show nearest coordinates (across all curves)."""
        if event.xdata is None or event.ydata is None or not self._plotted_lines:
            self.annot.set_visible(False)
            self._clear_click_marker()
            self.canvas.draw_idle()
            return

        if event.button != 1:
            return

        # find nearest point by Euclidean distance across ALL plotted curves
        best_dist = float("inf")
        best_x, best_y = 0, 0
        for line_obj, x_arr, y_arr in self._plotted_lines:
            if x_arr is None or y_arr is None:
                continue
            # squared Euclidean distance (avoid sqrt for performance)
            dx = x_arr - event.xdata
            dy = y_arr - event.ydata
            dist_arr = dx**2 + dy**2
            idx = np.argmin(dist_arr)
            dist = dist_arr[idx]
            if dist < best_dist:
                best_dist = dist
                best_x = x_arr[idx]
                best_y = y_arr[idx]

        self.annot.xy = (best_x, best_y)
        self.annot.set_text(f"x={best_x:.4g}\ny={best_y:.4g}")
        self.annot.set_visible(True)

        self._clear_click_marker()
        self._click_marker = self.ax.plot(best_x, best_y, "o", color="#ff3333", markersize=6)[0]

        self.canvas.draw_idle()

    def _clear_click_marker(self):
        if self._click_marker:
            try:
                self._click_marker.remove()
            except Exception:
                pass
            self._click_marker = None

    # ---- public API ----
    def plot_function(self, expr, x_range=(-10, 10), num=2000):
        """
        Plot a function given as a python expression string.
        Overlay mode: does NOT clear previous curves.
        Returns (success: bool, message: str).
        """
        try:
            import math
            from numpy import sin, cos, tan, exp, log, log10, sqrt, sinh, cosh, tanh, arcsin, arccos, arctan, pi, e, power
            safe_globals = {
                "__builtins__": {},
                "x": None,
                "sin": sin, "cos": cos, "tan": tan,
                "exp": exp, "log": log, "log10": log10, "sqrt": sqrt,
                "sinh": sinh, "cosh": cosh, "tanh": tanh,
                "asin": arcsin, "acos": arccos, "atan": arctan,
                "pi": pi, "e": e, "power": power,
                "abs": abs, "fabs": math.fabs,
            }

            x = np.linspace(float(x_range[0]), float(x_range[1]), num)
            safe_globals["x"] = x

            y = eval(expr, safe_globals)
            y = np.asarray(y, dtype=float)

            color = self._color_cycle[self._color_index % len(self._color_cycle)]
            self._color_index += 1

            line = self.ax.plot(x, y, color=color, linewidth=2, label=expr)[0]
            self._plotted_lines.append((line, x, y))

            # on first plot, set up grid and axes
            if len(self._plotted_lines) == 1:
                self.ax.axhline(0, color="#666666", linewidth=0.8)
                self.ax.axvline(0, color="#666666", linewidth=0.8)
                self.ax.grid(True, linestyle="--", alpha=0.4)
                self.ax.set_xlabel("x")
                self.ax.set_ylabel("f(x)")

            self.ax.legend(loc="upper right", fontsize=9)
            self.figure.tight_layout()
            self.canvas.draw_idle()

            return True, "OK"
        except Exception as e:
            return False, f"Error: {e}"

    def clear(self):
        """Clear all curves from the plot."""
        self.ax.clear()
        self.annot.set_visible(False)
        self._xdata = None
        self._ydata = None
        self._plotted_lines.clear()
        self._color_index = 0
        self._clear_click_marker()

        # re-create annotation on new axes
        self.annot = self.ax.annotate(
            "", xy=(0, 0), xytext=(15, 15), textcoords="offset points",
            bbox=dict(boxstyle="round,pad=0.3", fc="#ffffcc", ec="#888888", alpha=0.9),
            arrowprops=dict(arrowstyle="->", color="#444444"),
        )
        self.annot.set_visible(False)

        self.canvas.draw_idle()

    def save_figure(self, path):
        try:
            self.figure.savefig(path, dpi=200)
            return True, "Saved"
        except Exception as e:
            return False, f"Error: {e}"
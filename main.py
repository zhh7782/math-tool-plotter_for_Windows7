# -*- coding: utf-8 -*-
"""
Main GUI window - English, dark theme, 5 tabs, resizable, sliding tab switch with indicator
"""

import sys
import os
import traceback

# ============ GLOBAL EXCEPTION HOOK (prevents silent crash) ============
def _excepthook(exctype, value, tb):
    msg = "".join(traceback.format_exception(exctype, value, tb))
    print(msg)
    try:
        from PyQt5.QtWidgets import QMessageBox, QApplication
        # Only show dialog if QApplication exists
        if QApplication.instance():
            QMessageBox.critical(None, "Crash Report", msg[-2000:])  # truncate to last 2000 chars
    except Exception:
        pass

sys.excepthook = _excepthook
# =======================================================================

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit, QSplitter, QMessageBox,
    QFileDialog, QComboBox, QGroupBox, QScrollArea
)
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import (
    Qt, QPropertyAnimation, QEasingCurve, QPoint, QTimer, QSize,
    QParallelAnimationGroup
)

from calculator import BasicCalculator
from equation_solver import EquationSolver
from plotter import FunctionPlotter
from plotter3d import Plotter3D


def resource_path(relative_path):
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)


class SlidingTabWidget(QWidget):
    """Custom tab widget with horizontal slide animation + sliding indicator."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._tabs = []
        self._current_index = 0
        self._is_animating = False
        self._anim_group = None

        self._tab_bar_container = QWidget()
        self._tab_bar_container.setFixedHeight(44)
        self._tab_bar_container.setStyleSheet("background-color: #2d2d2d;")

        self._tab_bar_layout = QHBoxLayout(self._tab_bar_container)
        self._tab_bar_layout.setSpacing(0)
        self._tab_bar_layout.setContentsMargins(0, 0, 0, 0)

        self._indicator = QWidget(self._tab_bar_container)
        self._indicator.setStyleSheet("background-color: #007acc; border-radius: 1px;")
        self._indicator.setFixedHeight(3)
        self._indicator_anim = None

        self._content_area = QWidget()
        self._content_area.setAutoFillBackground(True)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        main_layout.addWidget(self._tab_bar_container)
        main_layout.addWidget(self._content_area)

    def addTab(self, widget, text):
        btn = QPushButton(text)
        btn.clicked.connect(lambda _, idx=len(self._tabs): self.switch_tab(idx))
        btn.setStyleSheet(
            "background-color: transparent; color: #d4d4d4; "
            "border: none; padding: 10px 16px; font-size: 13px;"
        )
        self._tab_bar_layout.addWidget(btn)
        self._tabs.append((btn, widget))
        widget.setParent(self._content_area)
        widget.show()
        self._update_layout(instant=True)

        if len(self._tabs) == 1:
            btn.setStyleSheet(
                "background-color: transparent; color: #ffffff; "
                "border: none; padding: 10px 16px; font-size: 13px; font-weight: bold;"
            )
            QTimer.singleShot(0, self._init_indicator)

    def _init_indicator(self):
        if not self._tabs:
            return
        btn = self._tabs[0][0]
        self._indicator.setFixedWidth(btn.width())
        self._indicator.move(btn.x(), self._tab_bar_container.height() - 3)
        self._indicator.show()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_layout(instant=not self._is_animating)
        if self._tabs:
            btn = self._tabs[self._current_index][0]
            self._indicator.setFixedWidth(btn.width())
            self._indicator.move(btn.x(), self._tab_bar_container.height() - 3)

    def _update_layout(self, instant=False):
        if not self._tabs:
            return
        rect = self._content_area.rect()
        for i, (_, widget) in enumerate(self._tabs):
            widget.setGeometry(rect.x() + i * rect.width(), rect.y(), rect.width(), rect.height())
        if instant:
            for i, (_, widget) in enumerate(self._tabs):
                widget.move(-self._current_index * rect.width() + i * rect.width(), 0)

    def switch_tab(self, index):
        if index == self._current_index or self._is_animating:
            return
        self._is_animating = True

        for i, (btn, _) in enumerate(self._tabs):
            if i == index:
                btn.setStyleSheet(
                    "background-color: transparent; color: #ffffff; "
                    "border: none; padding: 10px 16px; font-size: 13px; font-weight: bold;"
                )
            else:
                btn.setStyleSheet(
                    "background-color: transparent; color: #d4d4d4; "
                    "border: none; padding: 10px 16px; font-size: 13px;"
                )

        self._animate_indicator(index)
        self._animate_to_tab(index)
        self._current_index = index

    def _animate_indicator(self, target_index):
        if not self._tabs:
            return
        target_btn = self._tabs[target_index][0]
        target_x = target_btn.x()
        target_w = target_btn.width()

        anim_x = QPropertyAnimation(self._indicator, b"pos")
        anim_x.setDuration(220)
        anim_x.setStartValue(self._indicator.pos())
        anim_x.setEndValue(QPoint(target_x, self._tab_bar_container.height() - 3))
        anim_x.setEasingCurve(QEasingCurve.InOutQuad)

        anim_w = QPropertyAnimation(self._indicator, b"size")
        anim_w.setDuration(220)
        anim_w.setStartValue(self._indicator.size())
        anim_w.setEndValue(QSize(target_w, 3))
        anim_w.setEasingCurve(QEasingCurve.InOutQuad)

        anim_x.start()
        anim_w.start()
        self._indicator_anim = (anim_x, anim_w)

    def _animate_to_tab(self, target_index):
        rect = self._content_area.rect()
        direction = 1 if target_index > self._current_index else -1
        step = rect.width() * direction

        target_widget = self._tabs[target_index][1]
        target_widget.move(-self._current_index * rect.width() + target_index * rect.width(), 0)

        anim_group = QParallelAnimationGroup(self)

        current_widget = self._tabs[self._current_index][1]
        anim1 = QPropertyAnimation(current_widget, b"pos")
        anim1.setDuration(220)
        anim1.setStartValue(current_widget.pos())
        anim1.setEndValue(QPoint(current_widget.pos().x() - step, 0))
        anim1.setEasingCurve(QEasingCurve.InOutQuad)
        anim_group.addAnimation(anim1)

        anim2 = QPropertyAnimation(target_widget, b"pos")
        anim2.setDuration(220)
        anim2.setStartValue(target_widget.pos())
        anim2.setEndValue(QPoint(0, 0))
        anim2.setEasingCurve(QEasingCurve.InOutQuad)
        anim_group.addAnimation(anim2)

        def on_finished():
            self._is_animating = False
            for i, (_, w) in enumerate(self._tabs):
                w.move(-target_index * rect.width() + i * rect.width(), 0)

        anim_group.finished.connect(on_finished)
        anim_group.start()
        self._anim_group = anim_group


class MathToolWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MathTool Pro - All-in-One Math Utility")
        self.resize(1100, 750)
        self.setWindowIcon(QIcon(resource_path("icon.ico")))

        self.calc = BasicCalculator()
        self.solver = EquationSolver()
        self.plotter = FunctionPlotter()
        self.plotter3d = Plotter3D()

        self._setup_ui()
        self._apply_dark_theme()

    def _apply_dark_theme(self):
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #1e1e1e;
                color: #d4d4d4;
                font-family: 'Segoe UI', Arial;
                font-size: 13px;
            }
            QLineEdit {
                background-color: #2d2d2d;
                color: #d4d4d4;
                border: 1px solid #3a3a3a;
                border-radius: 4px;
                padding: 6px;
            }
            QLineEdit:focus {
                border: 1px solid #007acc;
            }
            QPushButton {
                background-color: #0e639c;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 6px 12px;
            }
            QPushButton:hover {
                background-color: #1177bb;
            }
            QPushButton:pressed {
                background-color: #0a4a75;
            }
            QTextEdit {
                background-color: #2d2d2d;
                color: #d4d4d4;
                border: 1px solid #3a3a3a;
                border-radius: 4px;
                font-family: 'Consolas', monospace;
                font-size: 13px;
            }
            QGroupBox {
                color: #d4d4d4;
                border: 1px solid #3a3a3a;
                border-radius: 4px;
                margin-top: 8px;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QComboBox {
                background-color: #2d2d2d;
                color: #d4d4d4;
                border: 1px solid #3a3a3a;
                border-radius: 4px;
                padding: 4px;
            }
            QDoubleSpinBox, QSpinBox {
                background-color: #2d2d2d;
                color: #d4d4d4;
                border: 1px solid #3a3a3a;
                border-radius: 4px;
                padding: 3px;
            }
            QSplitter::handle {
                background-color: #3a3a3a;
            }
            QSplitter::handle:vertical {
                height: 5px;
            }
            QSplitter::handle:horizontal {
                width: 5px;
            }
        """)

    def _setup_ui(self):
        tabs = SlidingTabWidget()
        tabs.addTab(self._build_calc_tab(), "Calculator")
        tabs.addTab(self._build_equation_tab(), "Equation Solver")
        tabs.addTab(self._build_calculus_tab(), "Calculus")
        tabs.addTab(self._build_plot_tab(), "2D Plotter")
        tabs.addTab(self._build_plot3d_tab(), "3D Plotter")
        self.setCentralWidget(tabs)

    # ---- Tab 1: Calculator ----
    def _build_calc_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        input_widget = QWidget()
        input_layout = QHBoxLayout(input_widget)
        input_layout.setContentsMargins(0, 0, 0, 0)
        self.calc_input = QLineEdit()
        self.calc_input.setPlaceholderText("Enter expression, e.g.: 2+3*sin(pi/2)^2")
        self.calc_input.returnPressed.connect(self._do_calc)
        calc_btn = QPushButton("Calculate")
        calc_btn.clicked.connect(self._do_calc)
        input_layout.addWidget(QLabel("Expr:"))
        input_layout.addWidget(self.calc_input)
        input_layout.addWidget(calc_btn)

        self.calc_result_text = QTextEdit()
        self.calc_result_text.setReadOnly(True)

        splitter = QSplitter(Qt.Vertical)
        splitter.addWidget(input_widget)
        splitter.addWidget(self.calc_result_text)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setHandleWidth(6)
        splitter.setOpaqueResize(False)

        layout.addWidget(splitter)
        return widget

    def _do_calc(self):
        expr = self.calc_input.text().strip()
        if expr:
            result = self.calc.evaluate(expr)
            self.calc_result_text.setText(result)

    # ---- Tab 2: Equation Solver ----
    def _build_equation_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        input_widget = QWidget()
        input_layout = QVBoxLayout(input_widget)
        input_layout.setContentsMargins(0, 0, 0, 0)

        single_group = QGroupBox("Single Equation")
        single_layout = QHBoxLayout(single_group)
        self.eq_input = QLineEdit()
        self.eq_input.setPlaceholderText("Enter equation, e.g.: x**2 - 4 = 0")
        eq_btn = QPushButton("Solve")
        eq_btn.clicked.connect(self._do_solve)
        single_layout.addWidget(QLabel("Eq:"))
        single_layout.addWidget(self.eq_input)
        single_layout.addWidget(eq_btn)

        sys_group = QGroupBox("System of Equations")
        sys_layout = QVBoxLayout(sys_group)
        self.sys_input = QLineEdit()
        self.sys_input.setPlaceholderText("Equations separated by comma, e.g.: x+y=5, x-y=1")
        self.sys_vars = QLineEdit()
        self.sys_vars.setPlaceholderText("Variables, e.g.: x, y")
        sys_btn = QPushButton("Solve System")
        sys_btn.clicked.connect(self._do_system_solve)
        sys_layout.addWidget(self.sys_input)
        sys_layout.addWidget(self.sys_vars)
        sys_layout.addWidget(sys_btn)

        input_layout.addWidget(single_group)
        input_layout.addWidget(sys_group)

        self.eq_output = QTextEdit()
        self.eq_output.setReadOnly(True)

        splitter = QSplitter(Qt.Vertical)
        splitter.addWidget(input_widget)
        splitter.addWidget(self.eq_output)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setHandleWidth(6)
        splitter.setOpaqueResize(False)

        layout.addWidget(splitter)
        return widget

    def _do_solve(self):
        eq = self.eq_input.text().strip()
        if eq:
            self.eq_output.setText(self.solver.solve_algebraic(eq))

    def _do_system_solve(self):
        eqs_text = self.sys_input.text().strip()
        vars_text = self.sys_vars.text().strip()
        if eqs_text and vars_text:
            equations = [e.strip() for e in eqs_text.split(",")]
            variables = [v.strip() for v in vars_text.split(",")]
            self.eq_output.setText(self.solver.system_solve(equations, variables))

    # ---- Tab 3: Calculus ----
    def _build_calculus_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        input_widget = QWidget()
        input_layout = QVBoxLayout(input_widget)
        input_layout.setContentsMargins(0, 0, 0, 0)

        deriv_group = QGroupBox("Derivative")
        deriv_layout = QHBoxLayout(deriv_group)
        self.deriv_input = QLineEdit()
        self.deriv_input.setPlaceholderText("Expression, e.g.: x**3 + 2*x")
        self.deriv_order = QComboBox()
        self.deriv_order.addItems(["1", "2", "3", "4", "5"])
        deriv_btn = QPushButton("Differentiate")
        deriv_btn.clicked.connect(self._do_derivative)
        deriv_layout.addWidget(QLabel("f(x):"))
        deriv_layout.addWidget(self.deriv_input)
        deriv_layout.addWidget(QLabel("Order:"))
        deriv_layout.addWidget(self.deriv_order)
        deriv_layout.addWidget(deriv_btn)

        integ_group = QGroupBox("Integral")
        integ_layout = QHBoxLayout(integ_group)
        self.integ_input = QLineEdit()
        self.integ_input.setPlaceholderText("Expression, e.g.: x**2")
        self.integ_lower = QLineEdit()
        self.integ_lower.setPlaceholderText("Lower (optional)")
        self.integ_upper = QLineEdit()
        self.integ_upper.setPlaceholderText("Upper (optional)")
        integ_btn = QPushButton("Integrate")
        integ_btn.clicked.connect(self._do_integral)
        integ_layout.addWidget(QLabel("f(x):"))
        integ_layout.addWidget(self.integ_input)
        integ_layout.addWidget(QLabel("a:"))
        integ_layout.addWidget(self.integ_lower)
        integ_layout.addWidget(QLabel("b:"))
        integ_layout.addWidget(self.integ_upper)
        integ_layout.addWidget(integ_btn)

        limit_group = QGroupBox("Limit")
        limit_layout = QHBoxLayout(limit_group)
        self.limit_input = QLineEdit()
        self.limit_input.setPlaceholderText("Expression, e.g.: sin(x)/x")
        self.limit_approach = QLineEdit()
        self.limit_approach.setPlaceholderText("Approach, e.g.: 0")
        limit_btn = QPushButton("Compute Limit")
        limit_btn.clicked.connect(self._do_limit)
        limit_layout.addWidget(QLabel("Expr:"))
        limit_layout.addWidget(self.limit_input)
        limit_layout.addWidget(QLabel("x->"))
        limit_layout.addWidget(self.limit_approach)
        limit_layout.addWidget(limit_btn)

        input_layout.addWidget(deriv_group)
        input_layout.addWidget(integ_group)
        input_layout.addWidget(limit_group)

        self.calculus_result_text = QTextEdit()
        self.calculus_result_text.setReadOnly(True)

        splitter = QSplitter(Qt.Vertical)
        splitter.addWidget(input_widget)
        splitter.addWidget(self.calculus_result_text)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setHandleWidth(6)
        splitter.setOpaqueResize(False)

        layout.addWidget(splitter)
        return widget

    def _do_derivative(self):
        expr = self.deriv_input.text().strip()
        order = int(self.deriv_order.currentText())
        if expr:
            result = self.solver.derivative(expr, order=order)
            self.calculus_result_text.setText(f"d^{order}/dx^{order} ({expr}) = {result}")

    def _do_integral(self):
        expr = self.integ_input.text().strip()
        lower = self.integ_lower.text().strip()
        upper = self.integ_upper.text().strip()
        if expr:
            if lower and upper:
                result = self.solver.integral(expr, definite=True, lower=lower, upper=upper)
                self.calculus_result_text.setText(f"int[{lower},{upper}] {expr} dx = {result}")
            else:
                result = self.solver.integral(expr)
                self.calculus_result_text.setText(f"int {expr} dx = {result}")

    def _do_limit(self):
        expr = self.limit_input.text().strip()
        approach = self.limit_approach.text().strip() or "0"
        if expr:
            result = self.solver.limit_calc(expr, approach=approach)
            self.calculus_result_text.setText(f"lim(x->{approach}) {expr} = {result}")

    # ---- Tab 4: 2D Plotter ----
    def _build_plot_tab(self):
        widget = QWidget()
        layout = QHBoxLayout(widget)

        control = QVBoxLayout()
        control.setSpacing(10)

        func_group = QGroupBox("Function y = f(x)")
        func_layout = QVBoxLayout(func_group)
        self.plot_input = QLineEdit()
        self.plot_input.setPlaceholderText("e.g.: x**2 or sin(x)")
        plot_btn = QPushButton("Plot")
        plot_btn.clicked.connect(self._do_plot)
        func_layout.addWidget(self.plot_input)
        func_layout.addWidget(plot_btn)

        range_group = QGroupBox("X Range")
        range_layout = QHBoxLayout(range_group)
        self.plot_xmin = QLineEdit("-10")
        self.plot_xmax = QLineEdit("10")
        range_layout.addWidget(QLabel("Min:"))
        range_layout.addWidget(self.plot_xmin)
        range_layout.addWidget(QLabel("Max:"))
        range_layout.addWidget(self.plot_xmax)

        btn_group = QGroupBox("Actions")
        btn_layout = QVBoxLayout(btn_group)
        clear_btn = QPushButton("Clear Plot")
        clear_btn.clicked.connect(self.plotter.clear)
        save_btn = QPushButton("Save Image")
        save_btn.clicked.connect(self._save_plot)
        btn_layout.addWidget(clear_btn)
        btn_layout.addWidget(save_btn)

        control.addWidget(func_group)
        control.addWidget(range_group)
        control.addWidget(btn_group)
        control.addStretch()

        control_widget = QWidget()
        control_widget.setLayout(control)
        control_widget.setMaximumWidth(280)

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(control_widget)
        splitter.addWidget(self.plotter.get_canvas())
        splitter.setStretchFactor(1, 1)
        splitter.setHandleWidth(6)
        splitter.setOpaqueResize(False)

        layout.addWidget(splitter)
        return widget

    def _do_plot(self):
        expr = self.plot_input.text().strip()
        if expr:
            try:
                xmin = float(self.plot_xmin.text())
                xmax = float(self.plot_xmax.text())
            except ValueError:
                xmin, xmax = -10, 10
            success, msg = self.plotter.plot_function(expr, x_range=(xmin, xmax))
            if not success:
                QMessageBox.warning(self, "Plot Error", msg)

    def _save_plot(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Plot", "", "PNG (*.png);;PDF (*.pdf);;SVG (*.svg)")
        if path:
            self.plotter.save_figure(path)
            QMessageBox.information(self, "Success", f"Plot saved to: {path}")

    # ---- Tab 5: 3D Plotter ----
    def _build_plot3d_tab(self):
        return self.plotter3d


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MathToolWindow()
    window.show()
    sys.exit(app.exec_())
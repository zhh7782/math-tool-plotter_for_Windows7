# -*- coding: utf-8 -*-
"""
3D plotting module: parametric surface + free modeling + preset geometries
with parameter tuning and transform (translate/rotate/scale)
"""

import numpy as np
import traceback
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QSpinBox,
    QPushButton, QGroupBox, QFileDialog, QMessageBox, QComboBox, QScrollArea,
    QDoubleSpinBox, QCheckBox
)
from PyQt5.QtCore import Qt
from matplotlib.figure import Figure
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import matplotlib
matplotlib.use("Qt5Agg")


def _apply_transform(vertices, tx=0, ty=0, tz=0, rx=0, ry=0, rz=0, sx=1, sy=1, sz=1):
    """Apply scale -> rotate -> translate to a list of vertices."""
    v = np.array(vertices, dtype=float)

    # scale
    S = np.diag([sx, sy, sz])
    v = v @ S.T

    # rotation (degrees -> radians), order: X then Y then Z
    rx, ry, rz = np.deg2rad([rx, ry, rz])
    if rx != 0:
        cx, sx_ = np.cos(rx), np.sin(rx)
        Rx = np.array([[1, 0, 0], [0, cx, -sx_], [0, sx_, cx]])
        v = v @ Rx.T
    if ry != 0:
        cy, sy_ = np.cos(ry), np.sin(ry)
        Ry = np.array([[cy, 0, sy_], [0, 1, 0], [-sy_, 0, cy]])
        v = v @ Ry.T
    if rz != 0:
        cz, sz_ = np.cos(rz), np.sin(rz)
        Rz = np.array([[cz, -sz_, 0], [sz_, cz, 0], [0, 0, 1]])
        v = v @ Rz.T

    # translate
    v[:, 0] += tx
    v[:, 1] += ty
    v[:, 2] += tz

    return [tuple(p) for p in v]


class Plotter3D(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        # ---- matplotlib figure + canvas ----
        self.figure = Figure(figsize=(8, 6))
        self.canvas = FigureCanvas(self.figure)
        self.canvas.setMinimumHeight(400)
        self.toolbar = NavigationToolbar(self.canvas, self)
        self.ax = self.figure.add_subplot(111, projection="3d")
        self._init_axes()

        # ---- control panel (scrollable) ----
        control_widget = QWidget()
        control = QVBoxLayout(control_widget)
        control.setSpacing(10)

        # --- mode switcher ---
        mode_group = QGroupBox("Mode")
        mode_layout = QHBoxLayout(mode_group)
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Function Surface", "Free Modeling"])
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        mode_layout.addWidget(QLabel("Mode:"))
        mode_layout.addWidget(self.mode_combo)
        control.addWidget(mode_group)

        # ============ Function Surface ============
        self.func_group = QGroupBox("Function z = f(x, y)")
        func_layout = QVBoxLayout(self.func_group)

        row1 = QHBoxLayout()
        self.func_input = QLineEdit()
        self.func_input.setPlaceholderText("e.g.: sin(sqrt(x**2+y**2))")
        self.func_input.returnPressed.connect(self.plot_surface)
        row1.addWidget(QLabel("f(x,y):"))
        row1.addWidget(self.func_input)

        row2 = QHBoxLayout()
        self.xmin_input = QLineEdit("-5")
        self.xmax_input = QLineEdit("5")
        self.ymin_input = QLineEdit("-5")
        self.ymax_input = QLineEdit("5")
        self.grid_input = QLineEdit("80")
        row2.addWidget(QLabel("x:"))
        row2.addWidget(self.xmin_input)
        row2.addWidget(self.xmax_input)
        row2.addWidget(QLabel("y:"))
        row2.addWidget(self.ymin_input)
        row2.addWidget(self.ymax_input)
        row2.addWidget(QLabel("grid:"))
        row2.addWidget(self.grid_input)

        self.plot_btn = QPushButton("Plot 3D Surface")
        self.plot_btn.clicked.connect(self.plot_surface)
        self.wireframe_btn = QPushButton("Toggle Wireframe")
        self.wireframe_btn.clicked.connect(self._toggle_wireframe)

        # ---- Clear / Grid / Axes+Ticks ----
        view_row = QHBoxLayout()
        self.clear_surf_btn = QPushButton("Clear")
        self.clear_surf_btn.clicked.connect(self._clear_surface)
        self.grid3d_check = QCheckBox("Grid")
        self.grid3d_check.setChecked(True)
        self.grid3d_check.toggled.connect(self._apply_view_options)
        self.axes3d_check = QCheckBox("Axes/Ticks")
        self.axes3d_check.setChecked(True)
        self.axes3d_check.toggled.connect(self._apply_view_options)
        view_row.addWidget(self.clear_surf_btn)
        view_row.addWidget(self.grid3d_check)
        view_row.addWidget(self.axes3d_check)

        func_layout.addLayout(row1)
        func_layout.addLayout(row2)
        func_layout.addWidget(self.plot_btn)
        func_layout.addWidget(self.wireframe_btn)
        func_layout.addLayout(view_row)
        control.addWidget(self.func_group)

        # ============ Free Modeling ============
        self.model_group = QGroupBox("Free 3D Modeling")
        model_layout = QVBoxLayout(self.model_group)

        vert_row = QHBoxLayout()
        self.vert_input = QLineEdit()
        self.vert_input.setPlaceholderText("Vertex (x,y,z), e.g.: 1,1,1")
        self.add_vert_btn = QPushButton("Add Vertex")
        self.add_vert_btn.clicked.connect(self._add_vertex)
        vert_row.addWidget(QLabel("Vertex:"))
        vert_row.addWidget(self.vert_input)
        vert_row.addWidget(self.add_vert_btn)

        face_row = QHBoxLayout()
        self.face_input = QLineEdit()
        self.face_input.setPlaceholderText("Face (indices 0-based), e.g.: 0,1,2")
        self.add_face_btn = QPushButton("Add Face")
        self.add_face_btn.clicked.connect(self._add_face)
        face_row.addWidget(QLabel("Face:"))
        face_row.addWidget(self.face_input)
        face_row.addWidget(self.add_face_btn)

        self.model_info = QLabel("Vertices: 0  Faces: 0")
        self.model_info.setWordWrap(True)

        model_btn_row = QHBoxLayout()
        self.clear_model_btn = QPushButton("Clear Model")
        self.clear_model_btn.clicked.connect(self._clear_model)
        self.save_model_btn = QPushButton("Save OBJ")
        self.save_model_btn.clicked.connect(self._save_obj)
        model_btn_row.addWidget(self.clear_model_btn)
        model_btn_row.addWidget(self.save_model_btn)

        model_layout.addLayout(vert_row)
        model_layout.addLayout(face_row)
        model_layout.addWidget(self.model_info)
        model_layout.addLayout(model_btn_row)

        # ============ Preset Geometries ============
        preset_group = QGroupBox("Preset Geometries")
        preset_layout = QVBoxLayout(preset_group)

        preset_row1 = QHBoxLayout()
        self.cube_btn = QPushButton("Cube")
        self.cube_btn.clicked.connect(self._preset_cube)
        self.sphere_btn = QPushButton("Sphere")
        self.sphere_btn.clicked.connect(self._preset_sphere)
        self.cyl_btn = QPushButton("Cylinder")
        self.cyl_btn.clicked.connect(self._preset_cylinder)
        self.cone_btn = QPushButton("Cone")
        self.cone_btn.clicked.connect(self._preset_cone)
        preset_row1.addWidget(self.cube_btn)
        preset_row1.addWidget(self.sphere_btn)
        preset_row1.addWidget(self.cyl_btn)
        preset_row1.addWidget(self.cone_btn)

        preset_row2 = QHBoxLayout()
        self.torus_btn = QPushButton("Torus")
        self.torus_btn.clicked.connect(self._preset_torus)
        self.pyramid_btn = QPushButton("Pyramid")
        self.pyramid_btn.clicked.connect(self._preset_pyramid)
        self.tetra_btn = QPushButton("Tetrahedron")
        self.tetra_btn.clicked.connect(self._preset_tetrahedron)
        self.octa_btn = QPushButton("Octahedron")
        self.octa_btn.clicked.connect(self._preset_octahedron)
        preset_row2.addWidget(self.torus_btn)
        preset_row2.addWidget(self.pyramid_btn)
        preset_row2.addWidget(self.tetra_btn)
        preset_row2.addWidget(self.octa_btn)

        preset_layout.addLayout(preset_row1)
        preset_layout.addLayout(preset_row2)

        self.param_group = QGroupBox("Geometry Parameters")
        self.param_layout = QVBoxLayout(self.param_group)
        self.param_layout.addWidget(QLabel("Select a preset above to see its parameters."))
        preset_layout.addWidget(self.param_group)

        model_layout.addWidget(preset_group)
        control.addWidget(self.model_group)

        # ============ Transform ============
        trans_group = QGroupBox("Transform (applied to current model)")
        trans_layout = QVBoxLayout(trans_group)

        t_row = QHBoxLayout()
        self.tx_spin = QDoubleSpinBox(); self.tx_spin.setRange(-100, 100); self.tx_spin.setSingleStep(0.5)
        self.ty_spin = QDoubleSpinBox(); self.ty_spin.setRange(-100, 100); self.ty_spin.setSingleStep(0.5)
        self.tz_spin = QDoubleSpinBox(); self.tz_spin.setRange(-100, 100); self.tz_spin.setSingleStep(0.5)
        t_row.addWidget(QLabel("Move X:")); t_row.addWidget(self.tx_spin)
        t_row.addWidget(QLabel("Y:")); t_row.addWidget(self.ty_spin)
        t_row.addWidget(QLabel("Z:")); t_row.addWidget(self.tz_spin)

        r_row = QHBoxLayout()
        self.rx_spin = QDoubleSpinBox(); self.rx_spin.setRange(-360, 360); self.rx_spin.setSingleStep(15)
        self.ry_spin = QDoubleSpinBox(); self.ry_spin.setRange(-360, 360); self.ry_spin.setSingleStep(15)
        self.rz_spin = QDoubleSpinBox(); self.rz_spin.setRange(-360, 360); self.rz_spin.setSingleStep(15)
        r_row.addWidget(QLabel("Rot X:")); r_row.addWidget(self.rx_spin)
        r_row.addWidget(QLabel("Y:")); r_row.addWidget(self.ry_spin)
        r_row.addWidget(QLabel("Z:")); r_row.addWidget(self.rz_spin)

        s_row = QHBoxLayout()
        self.sx_spin = QDoubleSpinBox(); self.sx_spin.setRange(0.1, 20); self.sx_spin.setSingleStep(0.5); self.sx_spin.setValue(1.0)
        self.sy_spin = QDoubleSpinBox(); self.sy_spin.setRange(0.1, 20); self.sy_spin.setSingleStep(0.5); self.sy_spin.setValue(1.0)
        self.sz_spin = QDoubleSpinBox(); self.sz_spin.setRange(0.1, 20); self.sz_spin.setSingleStep(0.5); self.sz_spin.setValue(1.0)
        s_row.addWidget(QLabel("Scale X:")); s_row.addWidget(self.sx_spin)
        s_row.addWidget(QLabel("Y:")); s_row.addWidget(self.sy_spin)
        s_row.addWidget(QLabel("Z:")); s_row.addWidget(self.sz_spin)

        trans_btn_row = QHBoxLayout()
        self.apply_trans_btn = QPushButton("Apply Transform")
        self.apply_trans_btn.clicked.connect(self._apply_transform)
        self.reset_trans_btn = QPushButton("Reset Transform")
        self.reset_trans_btn.clicked.connect(self._reset_transform)
        trans_btn_row.addWidget(self.apply_trans_btn)
        trans_btn_row.addWidget(self.reset_trans_btn)

        trans_layout.addLayout(t_row)
        trans_layout.addLayout(r_row)
        trans_layout.addLayout(s_row)
        trans_layout.addLayout(trans_btn_row)
        control.addWidget(trans_group)

        # ============ Common Actions ============
        action_group = QGroupBox("Actions")
        action_layout = QVBoxLayout(action_group)
        self.reset_view_btn = QPushButton("Reset View")
        self.reset_view_btn.clicked.connect(self._reset_view)
        self.save_fig_btn = QPushButton("Save Image")
        self.save_fig_btn.clicked.connect(self._save_figure)
        action_layout.addWidget(self.reset_view_btn)
        action_layout.addWidget(self.save_fig_btn)
        control.addWidget(action_group)

        control.addStretch()

        scroll = QScrollArea()
        scroll.setWidget(control_widget)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setMaximumWidth(340)

        # state
        self._vertices = []
        self._faces = []
        self._base_vertices = []
        self._wireframe = True
        self._current_params = {}
        self._current_preset = None

        # assemble
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(self.toolbar)
        left_layout.addWidget(self.canvas, 1)

        from PyQt5.QtWidgets import QSplitter
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left)
        splitter.addWidget(scroll)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 0)
        splitter.setHandleWidth(6)
        splitter.setOpaqueResize(False)

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(splitter)

        self._on_mode_changed(0)

    def _init_axes(self):
        self.ax.set_xlabel("X")
        self.ax.set_ylabel("Y")
        self.ax.set_zlabel("Z")
        self.ax.set_title("3D Plot")
        self.ax.view_init(elev=20, azim=45)

    def _on_mode_changed(self, index):
        if index == 0:
            self.func_group.setVisible(True)
            self.model_group.setVisible(False)
        else:
            self.func_group.setVisible(False)
            self.model_group.setVisible(True)

    # ==================== FUNCTION SURFACE ====================
    def plot_surface(self):
        expr = self.func_input.text().strip()
        if not expr:
            return
        try:
            xmin = float(self.xmin_input.text()); xmax = float(self.xmax_input.text())
            ymin = float(self.ymin_input.text()); ymax = float(self.ymax_input.text())
            grid = int(self.grid_input.text())
        except ValueError:
            QMessageBox.warning(self, "Input Error", "Invalid range or grid value.")
            return
        try:
            x = np.linspace(xmin, xmax, grid)
            y = np.linspace(ymin, ymax, grid)
            X, Y = np.meshgrid(x, y)
            safe_dict = {
                "x": X, "y": Y, "X": X, "Y": Y,
                "np": np, "sin": np.sin, "cos": np.cos, "tan": np.tan,
                "sqrt": np.sqrt, "exp": np.exp, "log": np.log, "abs": np.abs,
                "pi": np.pi, "e": np.e,
                "sinh": np.sinh, "cosh": np.cosh, "tanh": np.tanh,
                "arcsin": np.arcsin, "arccos": np.arccos, "arctan": np.arctan,
                "power": np.power, "arcsinh": np.arcsinh,
            }
            Z = eval(expr, {"__builtins__": {}}, safe_dict)
            self.ax.clear()
            self._init_axes()
            self.ax.plot_surface(
                X, Y, Z, cmap="viridis",
                linewidth=0.2 if self._wireframe else 0,
                edgecolor="k" if self._wireframe else "none",
                alpha=0.9
            )
            self.ax.set_title(f"z = {expr}")
            self._apply_view_options()
            self.canvas.draw()
        except Exception as e:
            traceback.print_exc()
            QMessageBox.warning(self, "Plot Error", f"Failed to plot: {e}")

    def _toggle_wireframe(self):
        self._wireframe = not self._wireframe
        self.plot_surface()

    # ==================== 3D VIEW OPTIONS ====================
    def _apply_view_options(self):
        try:
            self.ax.grid(self.grid3d_check.isChecked())
            if self.axes3d_check.isChecked():
                self.ax.set_axis_on()
            else:
                self.ax.set_axis_off()
            self.canvas.draw_idle()
        except Exception:
            pass

    def _clear_surface(self):
        try:
            self.ax.clear()
            self._init_axes()
            self._apply_view_options()
            self.canvas.draw_idle()
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Clear failed: {e}")

    # ==================== FREE MODELING ====================
    def _add_vertex(self):
        text = self.vert_input.text().strip()
        if not text:
            return
        try:
            parts = text.split(",")
            if len(parts) != 3:
                raise ValueError("Need exactly 3 coordinates")
            vertex = tuple(float(p.strip()) for p in parts)
            self._vertices.append(vertex)
            self.vert_input.clear()
            self._update_model_info()
            self._render_model()
        except ValueError:
            QMessageBox.warning(self, "Input Error", "Enter 3 numbers separated by commas, e.g.: 1,2,3")

    def _add_face(self):
        text = self.face_input.text().strip()
        if not text:
            return
        try:
            indices = [int(p.strip()) for p in text.split(",")]
            if any(i < 0 or i >= len(self._vertices) for i in indices):
                raise ValueError("Index out of range")
            if len(indices) < 3:
                raise ValueError("Face needs at least 3 vertices")
            self._faces.append(indices)
            self.face_input.clear()
            self._update_model_info()
            self._render_model()
        except ValueError as e:
            QMessageBox.warning(self, "Input Error", str(e))

    def _clear_model(self):
        self._vertices = []
        self._faces = []
        self._base_vertices = []
        self._current_preset = None
        self._update_model_info()
        self.ax.clear()
        self._init_axes()
        self.canvas.draw()

    def _update_model_info(self):
        self.model_info.setText(f"Vertices: {len(self._vertices)}  Faces: {len(self._faces)}")

    def _render_model(self):
        try:
            if not self._vertices:
                return
            self.ax.clear()
            self._init_axes()
            verts = np.array(self._vertices)
            poly_list = []
            for face in self._faces:
                poly = [self._vertices[i] for i in face if 0 <= i < len(self._vertices)]
                if len(poly) >= 3:
                    poly_list.append(poly)
            if poly_list:
                collection = Poly3DCollection(
                    poly_list, facecolors=(0.2, 0.5, 0.8, 0.6),
                    linewidths=1.0, edgecolors="k"
                )
                self.ax.add_collection3d(collection)
            if len(verts) > 0:
                self.ax.set_xlim(verts[:, 0].min() - 1, verts[:, 0].max() + 1)
                self.ax.set_ylim(verts[:, 1].min() - 1, verts[:, 1].max() + 1)
                self.ax.set_zlim(verts[:, 2].min() - 1, verts[:, 2].max() + 1)
            self.ax.set_title("Free 3D Model")
            self._apply_view_options()
            self.canvas.draw_idle()
        except Exception as e:
            traceback.print_exc()
            QMessageBox.warning(self, "Render Error", f"Failed to render: {e}")

    # ==================== PARAMETER PANEL ====================
    def _build_param_panel(self, preset_name):
        try:
            for i in reversed(range(self.param_layout.count())):
                w = self.param_layout.itemAt(i).widget()
                if w:
                    w.setParent(None)

            self._param_widgets = {}

            def add_spin(name, label, minv, maxv, step, default):
                row = QHBoxLayout()
                spin = QDoubleSpinBox() if isinstance(default, float) else QSpinBox()
                spin.setRange(minv, maxv)
                spin.setSingleStep(step)
                spin.setValue(default)
                row.addWidget(QLabel(label))
                row.addWidget(spin)
                self.param_layout.addLayout(row)
                self._param_widgets[name] = spin

            if preset_name == "cube":
                add_spin("size", "Size:", 0.5, 10, 0.5, 2.0)
            elif preset_name == "sphere":
                add_spin("radius", "Radius:", 0.5, 10, 0.5, 1.5)
                add_spin("U", "Lon segments:", 6, 60, 1, 24)
                add_spin("V", "Lat segments:", 6, 60, 1, 16)
            elif preset_name in ("cylinder", "cone"):
                add_spin("radius", "Radius:", 0.5, 10, 0.5, 1.0)
                add_spin("height", "Height:", 0.5, 15, 0.5, 3.0)
                add_spin("segments", "Segments:", 8, 60, 1, 30)
            elif preset_name == "torus":
                add_spin("R", "Major R:", 0.5, 10, 0.5, 1.5)
                add_spin("r", "Minor r:", 0.1, 5, 0.1, 0.5)
                add_spin("U", "U segments:", 8, 60, 1, 24)
                add_spin("V", "V segments:", 6, 40, 1, 12)
            elif preset_name == "pyramid":
                add_spin("base", "Base half-width:", 0.5, 10, 0.5, 1.0)
                add_spin("height", "Height:", 0.5, 15, 0.5, 2.0)
            elif preset_name in ("tetrahedron", "octahedron"):
                add_spin("size", "Size:", 0.5, 10, 0.5, 1.5)

            regen_btn = QPushButton("Regenerate with Parameters")
            regen_btn.clicked.connect(lambda: self._regen_current_preset())
            self.param_layout.addWidget(regen_btn)
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Param panel build failed: {e}")

    def _get_param(self, name, default):
        if name in self._param_widgets:
            return self._param_widgets[name].value()
        return default

    def _regen_current_preset(self):
        if self._current_preset:
            self._current_preset()

    # ==================== PRESET GEOMETRIES (all wrapped) ====================
    def _set_model(self, vertices, faces, preset_name):
        try:
            self._base_vertices = list(vertices)
            self._vertices = list(vertices)
            self._faces = faces
            self._current_preset = getattr(self, f"_preset_{preset_name}")
            self._build_param_panel(preset_name)
            self._update_model_info()
            self._render_model()
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Set model failed: {e}")

    def _preset_cube(self):
        try:
            s = self._get_param("size", 2.0)
            self._set_model(
                [(-s/2, -s/2, -s/2), (s/2, -s/2, -s/2), (s/2, s/2, -s/2), (-s/2, s/2, -s/2),
                 (-s/2, -s/2,  s/2), (s/2, -s/2,  s/2), (s/2, s/2,  s/2), (-s/2, s/2,  s/2)],
                [[0,1,2,3],[4,5,6,7],[0,1,5,4],[2,3,7,6],[0,3,7,4],[1,2,6,5]],
                "cube"
            )
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Cube: {e}")

    def _preset_sphere(self):
        try:
            radius = self._get_param("radius", 1.5)
            U = max(3, int(self._get_param("U", 24)))
            V = max(3, int(self._get_param("V", 16)))
            vertices, faces = [], []
            for i in range(U + 1):
                theta = np.pi * i / U
                for j in range(V):
                    phi = 2 * np.pi * j / V
                    vertices.append((
                        radius * np.sin(theta) * np.cos(phi),
                        radius * np.sin(theta) * np.sin(phi),
                        radius * np.cos(theta)
                    ))
            for i in range(U):
                for j in range(V):
                    v0 = i * V + j
                    v1 = i * V + (j + 1) % V
                    v2 = (i + 1) * V + (j + 1) % V
                    v3 = (i + 1) * V + j
                    faces.append([v0, v1, v2]); faces.append([v0, v2, v3])
            self._set_model(vertices, faces, "sphere")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Sphere: {e}")

    def _preset_cylinder(self):
        try:
            radius = self._get_param("radius", 1.0)
            height = self._get_param("height", 3.0)
            segments = max(3, int(self._get_param("segments", 30)))
            vertices, faces = [], []
            half_h = height / 2
            for j in range(segments):
                a = 2 * np.pi * j / segments
                vertices.append((radius * np.cos(a), radius * np.sin(a), -half_h))
            for j in range(segments):
                a = 2 * np.pi * j / segments
                vertices.append((radius * np.cos(a), radius * np.sin(a), half_h))
            bc, tc = len(vertices), len(vertices) + 1
            vertices.append((0, 0, -half_h)); vertices.append((0, 0, half_h))
            for j in range(segments):
                nj = (j + 1) % segments
                v0, v1, v2, v3 = j, nj, segments + nj, segments + j
                faces.append([v0, v1, v2]); faces.append([v0, v2, v3])
                faces.append([bc, nj, j]); faces.append([tc, segments + j, segments + nj])
            self._set_model(vertices, faces, "cylinder")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Cylinder: {e}")

    def _preset_cone(self):
        try:
            radius = self._get_param("radius", 1.0)
            height = self._get_param("height", 3.0)
            segments = max(3, int(self._get_param("segments", 30)))
            vertices, faces = [], []
            half_h = height / 2
            for j in range(segments):
                a = 2 * np.pi * j / segments
                vertices.append((radius * np.cos(a), radius * np.sin(a), -half_h))
            apex = len(vertices); vertices.append((0, 0, half_h))
            bc = len(vertices); vertices.append((0, 0, -half_h))
            for j in range(segments):
                nj = (j + 1) % segments
                faces.append([j, nj, apex]); faces.append([bc, nj, j])
            self._set_model(vertices, faces, "cone")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Cone: {e}")

    def _preset_torus(self):
        try:
            R = self._get_param("R", 1.5)
            r = self._get_param("r", 0.5)
            U = max(3, int(self._get_param("U", 24)))
            V = max(3, int(self._get_param("V", 12)))
            vertices, faces = [], []
            for i in range(U):
                u = 2 * np.pi * i / U
                for j in range(V):
                    v = 2 * np.pi * j / V
                    vertices.append((
                        (R + r * np.cos(v)) * np.cos(u),
                        (R + r * np.cos(v)) * np.sin(u),
                        r * np.sin(v)
                    ))
            for i in range(U):
                for j in range(V):
                    v0 = i * V + j
                    v1 = i * V + (j + 1) % V
                    v2 = ((i + 1) % U) * V + (j + 1) % V
                    v3 = ((i + 1) % U) * V + j
                    faces.append([v0, v1, v2]); faces.append([v0, v2, v3])
            self._set_model(vertices, faces, "torus")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Torus: {e}")

    def _preset_pyramid(self):
        try:
            b = self._get_param("base", 1.0)
            h = self._get_param("height", 2.0)
            self._set_model(
                [(-b, -b, 0), (b, -b, 0), (b, b, 0), (-b, b, 0), (0, 0, h)],
                [[0,1,2,3],[0,1,4],[1,2,4],[2,3,4],[3,0,4]],
                "pyramid"
            )
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Pyramid: {e}")

    def _preset_tetrahedron(self):
        try:
            s = self._get_param("size", 1.5)
            self._set_model(
                [(0, 0, 0), (s, 0, 0),
                 (s/2, s*np.sqrt(3)/2, 0),
                 (s/2, s*np.sqrt(3)/6, s*np.sqrt(2/3))],
                [[0,1,2],[0,1,3],[1,2,3],[2,0,3]],
                "tetrahedron"
            )
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Tetrahedron: {e}")

    def _preset_octahedron(self):
        try:
            s = self._get_param("size", 1.2)
            self._set_model(
                [(s,0,0),(-s,0,0),(0,s,0),(0,-s,0),(0,0,s),(0,0,-s)],
                [[0,2,4],[2,1,4],[1,3,4],[3,0,4],[0,3,5],[3,1,5],[1,2,5],[2,0,5]],
                "octahedron"
            )
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Octahedron: {e}")

    # ==================== TRANSFORM ====================
    def _apply_transform(self):
        try:
            if not self._base_vertices:
                QMessageBox.information(self, "Info", "Generate a model first.")
                return
            tx = self.tx_spin.value(); ty = self.ty_spin.value(); tz = self.tz_spin.value()
            rx = self.rx_spin.value(); ry = self.ry_spin.value(); rz = self.rz_spin.value()
            sx = self.sx_spin.value(); sy = self.sy_spin.value(); sz = self.sz_spin.value()
            self._vertices = _apply_transform(self._base_vertices, tx, ty, tz, rx, ry, rz, sx, sy, sz)
            self._base_vertices = list(self._vertices)
            self._render_model()
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Transform failed: {e}")

    def _reset_transform(self):
        try:
            for spin in (self.tx_spin, self.ty_spin, self.tz_spin,
                         self.rx_spin, self.ry_spin, self.rz_spin):
                spin.setValue(0)
            self.sx_spin.setValue(1); self.sy_spin.setValue(1); self.sz_spin.setValue(1)
            if self._base_vertices and self._faces:
                self._regen_current_preset()
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Reset transform failed: {e}")

    # ==================== COMMON ====================
    def _save_obj(self):
        if not self._vertices:
            QMessageBox.information(self, "Info", "No model to save.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save OBJ", "", "Wavefront OBJ (*.obj)")
        if path:
            try:
                with open(path, "w") as f:
                    f.write("# Exported from MathTool Pro\n")
                    for v in self._vertices:
                        f.write(f"v {v[0]} {v[1]} {v[2]}\n")
                    for face in self._faces:
                        f.write("f " + " ".join(str(i + 1) for i in face) + "\n")
                QMessageBox.information(self, "Success", f"Model saved to: {path}")
            except Exception as e:
                QMessageBox.warning(self, "Save Error", str(e))

    def _reset_view(self):
        try:
            self.ax.view_init(elev=20, azim=45)
            self.canvas.draw()
        except Exception:
            pass

    def _save_figure(self):
        path, _ = QFileDialog.getSaveFileName(self, "Save Figure", "", "PNG (*.png);;PDF (*.pdf);;SVG (*.svg)")
        if path:
            try:
                self.figure.savefig(path, dpi=150, bbox_inches="tight")
                QMessageBox.information(self, "Success", f"Figure saved to: {path}")
            except Exception as e:
                QMessageBox.warning(self, "Save Error", f"Failed: {e}")

    def clear(self):
        self._clear_model()

    def get_canvas(self):
        return self.canvas
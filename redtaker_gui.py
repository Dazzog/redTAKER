import sys
from pathlib import Path
from PySide6 import QtCore, QtWidgets, QtGui
import qdarktheme

class RedtakerGUIProcess(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()

        fid = QtGui.QFontDatabase.addApplicationFont(resource_path("assets/MaterialSymbolsOutlined.ttf"))
        family = QtGui.QFontDatabase.applicationFontFamilies(fid)[0]

        self.icon_font = QtGui.QFont(family)
        self.icon_font.setPointSize(18)

        self.setWindowTitle("RedTAKER GUI")
        qdarktheme.setup_theme(theme="auto", custom_colors={"primary": "#8571c9"})

        self.resize(800, 600)

        self._buffer = ""
        self._last_progress_line = ""

        # Layouts
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(16, 4, 16, 16)
        layout.setSpacing(16)

        # Input group
        input_group = QtWidgets.QGroupBox("Search options")
        input_layout = QtWidgets.QFormLayout(input_group)
        input_layout.setContentsMargins(12, 18, 12, 12)
        input_layout.setSpacing(12)

        self.rb_query = QtWidgets.QRadioButton("Query")
        self.rb_creator = QtWidgets.QRadioButton("Creator")
        self.rb_query.setChecked(True)
        radio_layout = QtWidgets.QHBoxLayout()
        radio_layout.addWidget(self.rb_query)
        radio_layout.addWidget(self.rb_creator)
        layout.addWidget(input_group)
        input_layout.addRow("Search type:", radio_layout)

        self.le_input = QtWidgets.QLineEdit()
        input_layout.addRow("Query:", self.le_input)

        # Count input
        self.sb_count = QtWidgets.QSpinBox()
        self.sb_count.setMinimum(1)
        self.sb_count.setMaximum(1000)
        self.sb_count.setValue(69)
        input_layout.addRow("Number of clips:", self.sb_count)

        # Path input
        self.le_path = QtWidgets.QLineEdit(str(Path.cwd()))
        btn_browse = self.IconButton("\ue2c7")
        path_layout = QtWidgets.QHBoxLayout()
        path_layout.addWidget(self.le_path)
        path_layout.addWidget(btn_browse)
        input_layout.addRow("Download path:", path_layout)

        btn_browse.clicked.connect(self.browse_path)

        # Progress Bar
        self.progress_bar = QtWidgets.QProgressBar()
        layout.addWidget(self.progress_bar)

        # Console (log output)
        self.console = QtWidgets.QPlainTextEdit()
        self.console.setReadOnly(True)
        # Monospace
        candidates = ["Cascadia Mono", "Consolas"]
        for fam in candidates:
            if fam in QtGui.QFontDatabase.families():
                f = QtGui.QFont(fam)
                break
        else:
            f = QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.FixedFont)
        f.setPointSize(10)
        self.console.setFont(f)
        layout.addWidget(self.console)

        # Buttons
        btn_row = QtWidgets.QHBoxLayout()

        self.btn_start = QtWidgets.QPushButton(" Start")
        self.btn_start.setObjectName("btnStart")
        self.btn_start.setCursor(QtCore.Qt.PointingHandCursor)
        self.btn_start.setSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        f = self.btn_start.font()
        f.setBold(True)
        f.setPointSize(int(f.pointSize() * 1.25))
        self.btn_start.setFont(f)
        self.btn_start.setIcon(self.qicon_from_glyph("\ue1c4"))
        self.btn_start.setIconSize(QtCore.QSize(32, 32))

        self.btn_start.setStyleSheet("""
        QPushButton#btnStart {
            border-radius: 8px;
            padding: 8px 18px;
        }
        """)
        btn_row.addWidget(self.btn_start)

        self.btn_stop = QtWidgets.QPushButton(" Stop")
        self.btn_stop.setIcon(self.qicon_from_glyph("\ue5c9"))
        self.btn_stop.setIconSize(QtCore.QSize(24, 24))
        self.btn_stop.setEnabled(False)
        self.btn_stop.setSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        btn_row.addWidget(self.btn_stop, 0, QtCore.Qt.AlignBottom)

        btn_row.addStretch()

        layout.addLayout(btn_row)

        # Connect signals
        self.btn_start.clicked.connect(self.start_process)
        self.btn_stop.clicked.connect(self.stop_process)

        self.proc = None

    def browse_path(self):
        dir_path = QtWidgets.QFileDialog.getExistingDirectory(self, "Select download folder", str(Path.cwd()))
        if dir_path:
            self.le_path.setText(dir_path)

    def start_process(self):
        if self.proc and self.proc.state() != QtCore.QProcess.NotRunning:
            return  # Already running

        input_text = self.le_input.text().strip()
        if not input_text:
            QtWidgets.QMessageBox.warning(self, "Input error", "Please enter a query or creator.")
            return
        count = self.sb_count.value()
        path = self.le_path.text().strip()
        if not Path(path).exists():
            QtWidgets.QMessageBox.warning(self, "Path error", "Please select a valid directory.")
            return

        args = []
        if self.rb_query.isChecked():
            args += ["--query", input_text]
        else:
            args += ["--creator", input_text]
        args += ["--count", str(count)]
        args += ["--path", path]

        self.proc = QtCore.QProcess(self)
        self.proc.setProcessChannelMode(QtCore.QProcess.MergedChannels)
        self.proc.readyReadStandardOutput.connect(self.handle_stdout)
        self.proc.finished.connect(self.process_finished)


        cli, is_exe = _find_cli_candidate()
        if cli is None:
            QtWidgets.QMessageBox.critical(self, "Not found",
                                           "redtaker.exe / redtaker.py not found.\nPlace it next to this GUI.")
            return

        if is_exe:
            program = cli
            full_args = args
        else:
            program = sys.executable
            full_args = [cli] + args

        self.proc.start(program, full_args)

        if not self.proc.waitForStarted(3000):
            QtWidgets.QMessageBox.critical(self, "Error", "Failed to start redtaker.py process.")
            self.proc = None
            return

        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.progress_bar.setValue(0)
        self.console.clear()

    def stop_process(self):
        if self.proc and self.proc.state() != QtCore.QProcess.NotRunning:
            self.proc.terminate()  # Höfliches Beenden anfordern

            # Timer zum Erzwingen des Kill nach 2 Sek.
            QtCore.QTimer.singleShot(2000, self._force_kill_if_running)

            self.console.appendPlainText("Process terminate requested...")

            self.btn_stop.setEnabled(False)
            self.btn_start.setEnabled(True)

    def _force_kill_if_running(self):
        if self.proc and self.proc.state() != QtCore.QProcess.NotRunning:
            self.console.appendPlainText("Process did not terminate, forcing kill.")
            self.proc.kill()

    def handle_stdout(self):
        data = self.proc.readAllStandardOutput().data().decode("utf-8", errors="ignore")

        # Aufsplitten in Zeilen, dabei \r behandeln
        parts = data.split('\r')

        # Erste Part kann auch noch \n enthalten, spalte weiter auf
        first_part_lines = parts[0].split('\n')
        for line in first_part_lines[:-1]:
            self.console.appendPlainText(line)
        # Letzte Zeile eventuell nicht abgeschlossen, arbeite separat
        last_line = first_part_lines[-1]

        for part in parts[1:]:
            if '\n' in part:
                # Schreibe letzte saved_progress zuerst
                if last_line.strip():
                    self.console.appendPlainText(last_line)
                # Überschreibe Fortschrittsbalken-Zeile
                progress_line, *rest = part.split('\n', 1)
                self._replace_last_console_line(progress_line)
                last_line = rest[0] if rest else ""
            else:
                self._replace_last_console_line(part)
                last_line = ""

        # Falls am Ende noch eine nicht abgeschlossene Zeile vorliegt, speichern
        if last_line.strip():
            self.console.appendPlainText(last_line)

        # Fortschrittsbalken extrahieren
        import re
        m = re.search(r"(\d+)%\|", data)
        if m:
            pct = int(m.group(1))
            self.progress_bar.setValue(pct)

    def _replace_last_console_line(self, line):
        cursor = self.console.textCursor()
        cursor.movePosition(QtGui.QTextCursor.End)
        # Gehe zeilenweise nach oben, soweit letzte Zeile überschrieben wird
        cursor.select(QtGui.QTextCursor.LineUnderCursor)
        cursor.removeSelectedText()
        cursor.deletePreviousChar()  # Lösche Zeilenumbruch
        cursor.insertText(line)
        self.console.setTextCursor(cursor)

    def process_finished(self):
        self.console.appendPlainText("\nProcess finished.")
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.progress_bar.setValue(100)

    def qicon_from_glyph(self, glyph: str) -> QtGui.QIcon:
        # Take color from palette if not explicitly specified
        pal = QtWidgets.QApplication.palette()
        col_norm = pal.buttonText().color()
        col_dis = pal.color(QtGui.QPalette.Disabled, QtGui.QPalette.ButtonText)
        point_size = 20
        icon_font = self.icon_font

        def _render(col: QtGui.QColor) -> QtGui.QPixmap:
            fm = QtGui.QFontMetrics(icon_font)
            w = max(fm.horizontalAdvance(glyph), point_size) + 2
            h = max(fm.height(), point_size) + 2

            dpr = QtGui.QGuiApplication.primaryScreen().devicePixelRatio() or 1
            pm = QtGui.QPixmap(int(w * dpr), int(h * dpr))
            pm.fill(QtCore.Qt.transparent)
            pm.setDevicePixelRatio(dpr)

            p = QtGui.QPainter(pm)
            p.setRenderHint(QtGui.QPainter.Antialiasing, True)
            p.setFont(icon_font)
            p.setPen(col)
            p.drawText(QtCore.QRectF(0, 0, w, h), QtCore.Qt.AlignCenter, glyph)
            p.end()
            return pm

        icon = QtGui.QIcon()
        icon.addPixmap(_render(col_norm), QtGui.QIcon.Normal, QtGui.QIcon.Off)
        icon.addPixmap(_render(col_dis), QtGui.QIcon.Disabled, QtGui.QIcon.Off)
        return icon

    def IconButton(
            self,
            label: str | None = None,
    ) -> QtWidgets.QPushButton:
        btn = QtWidgets.QPushButton(label)
        btn.setFont(self.icon_font)
        btn.setCursor(QtCore.Qt.PointingHandCursor)

        btn.setStyleSheet("QPushButton { padding: 2px 4px; }")

        return btn

def resource_path(rel: str) -> str:
    base = getattr(sys, "_MEIPASS", Path(__file__).parent)
    return str(Path(base, rel))

def _base_dir() -> Path:
    return Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent

def _find_cli_candidate():
    """Prefer redtaker.exe next to the GUI, otherwise redtaker.py (in the same folder)."""
    base = _base_dir()
    cand_exe = base / "redtaker.exe"
    if cand_exe.exists():
        return str(cand_exe), True
    cand_py = base / "redtaker.py"
    if cand_py.exists():
        return str(cand_py), False
    # Fallback: search in working directory
    if Path("redtaker.exe").exists():
        return "redtaker.exe", True
    if Path("redtaker.py").exists():
        return "redtaker.py", False
    return None, None

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    app.setWindowIcon(QtGui.QIcon(resource_path("assets/icon.ico")))
    app.setFont(QtGui.QFont("Segoe UI", 10))

    window = RedtakerGUIProcess()
    window.show()

    sys.exit(app.exec())

import sys
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QLineEdit
)
from PySide6.QtWebEngineCore import QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView

APP_DIR = Path(__file__).resolve().parent
ORB_DIR = APP_DIR / "neural-orb"


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ORB_DIR), **kwargs)

    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
Thread(target=server.serve_forever, daemon=True).start()
port = server.server_address[1]


class PrimWindow(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("PRIM — Neural Orb")
        self.resize(900, 700)

        self.setWindowFlags(
            Qt.WindowType.Window |
            Qt.WindowType.FramelessWindowHint
        )
        self.setStyleSheet("background-color: #050507;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(45, 30, 45, 25)
        layout.setSpacing(12)

        title = QLabel("PRIM")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("""
            color: white;
            font-size: 25px;
            font-weight: bold;
            letter-spacing: 7px;
            background: transparent;
        """)
        layout.addWidget(title)
        layout.addStretch()

        self.orb_view = QWebEngineView()
        self.orb_view.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )
        self.orb_view.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground, False
        )
        self.orb_view.setStyleSheet(
            "background-color: #050507; border: none;"
        )
        self.orb_view.page().setBackgroundColor(QColor(5, 5, 7, 255))
        self.orb_view.settings().setAttribute(
            QWebEngineSettings.WebAttribute.WebGLEnabled, True
        )
        self.orb_view.setFixedHeight(440)

        layout.addWidget(
            self.orb_view, 0, Qt.AlignmentFlag.AlignCenter
        )
        layout.addStretch()

        orb_text = QLabel("PRIM")
        orb_text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        orb_text.setStyleSheet("""
            color: cyan;
            font-size: 14px;
            letter-spacing: 5px;
            background: transparent;
        """)
        layout.addWidget(orb_text)
        layout.addStretch()

        terminal = QLineEdit()
        terminal.setPlaceholderText(">_ Talk to PRIM")
        terminal.setStyleSheet("""
            QLineEdit {
                color: white;
                background: transparent;
                border: none;
                border-bottom: 1px solid rgba(100, 220, 255, 150);
                padding: 12px;
                font-size: 16px;
                font-family: monospace;
            }
        """)
        layout.addWidget(terminal)

        self.orb_view.setUrl(
            QUrl(f"http://127.0.0.1:{port}/prim.html")
        )


app = QApplication(sys.argv)
window = PrimWindow()
window.show()

app.aboutToQuit.connect(server.shutdown)
app.aboutToQuit.connect(server.server_close)

sys.exit(app.exec())

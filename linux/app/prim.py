import sys
import os
import json
import re
import uuid
from datetime import datetime
import base64
import mimetypes
import urllib.request
import subprocess
import signal
import time
import platform
import shutil
from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread, Event

from PySide6.QtCore import Qt, QUrl, QThread, Signal, QEvent, QPoint
from PySide6.QtGui import QColor, QFont, QTextCharFormat, QTextCursor, QStandardItemModel, QStandardItem
from PySide6.QtWidgets import (
    QApplication, QWidget, QDialog, QVBoxLayout, QHBoxLayout, QCompleter,
    QLabel, QLineEdit, QPlainTextEdit, QPushButton, QFileDialog,
    QListWidget, QListWidgetItem, QInputDialog, QMessageBox, QMenu
)
from PySide6.QtWebEngineCore import QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView


APP_DIR = Path(__file__).resolve().parent
ORB_DIR = APP_DIR / "neural-orb"
AI_URL = "http://127.0.0.1:8080/v1/chat/completions"
MODEL_DIR = APP_DIR.parent / "models"
LLAMA_SERVER_BIN = Path.home() / "AM-Project-runtime/llama.cpp/build/bin/llama-server"

MEMORY_DIR = APP_DIR.parent / "memory"
HISTORY_FILE = MEMORY_DIR / "am_history.json"
MEMORY_FILE = MEMORY_DIR / "am_memory.json"
SESSIONS_DIR = MEMORY_DIR / "sessions"
SESSION_INDEX_FILE = MEMORY_DIR / "session_index.json"


def load_history():
    try:
        data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            return []
        return [
            item for item in data
            if isinstance(item, dict)
            and item.get("role") in ("user", "assistant")
            and isinstance(item.get("content"), str)
            and item["content"].strip()
        ]
    except (OSError, json.JSONDecodeError):
        return []


def save_history(messages):
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    history = [
        {"role": item["role"], "content": item["content"]}
        for item in messages
        if item.get("role") in ("user", "assistant")
        and isinstance(item.get("content"), str)
    ]
    temp = HISTORY_FILE.with_suffix(".json.tmp")
    temp.write_text(
        json.dumps(history, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    temp.replace(HISTORY_FILE)


def load_memory():
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    try:
        data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("facts"), list):
            return data
    except (OSError, json.JSONDecodeError):
        pass
    data = {"facts": []}
    MEMORY_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    return data


def save_memory(data):
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    temp = MEMORY_FILE.with_suffix(".json.tmp")
    temp.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    temp.replace(MEMORY_FILE)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ORB_DIR), **kwargs)

    def log_message(self, *args):
        pass


server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
Thread(target=server.serve_forever, daemon=True).start()
port = server.server_address[1]


class ChatWorker(QThread):
    reply_ready = Signal(str)
    error = Signal(str)
    cancelled = Signal()

    def __init__(self, messages, model=None, parent=None):
        super().__init__(parent)
        self.messages = messages
        self.model = model
        self.cancel_event = Event()
        self.response = None

    def cancel(self):
        self.cancel_event.set()
        if self.response is not None:
            try:
                self.response.close()
            except Exception:
                pass

    def run(self):
        answer = ""
        try:
            payload = {
                "messages": self.messages,
                "max_tokens": 512,
                "temperature": 0.7,
                "stream": True,
                "chat_template_kwargs": {"enable_thinking": False}
            }
            request = urllib.request.Request(
                AI_URL,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            self.response = urllib.request.urlopen(request, timeout=300)

            for raw_line in self.response:
                if self.cancel_event.is_set():
                    self.cancelled.emit()
                    return

                line = raw_line.decode("utf-8").strip()
                if not line.startswith("data:"):
                    continue

                data = line[5:].strip()
                if data == "[DONE]":
                    break

                try:
                    event = json.loads(data)
                    delta = event["choices"][0].get("delta", {})
                    answer += delta.get("content") or ""
                except (ValueError, KeyError, IndexError):
                    continue

            if self.cancel_event.is_set():
                self.cancelled.emit()
            elif not answer.strip():
                raise RuntimeError("The model returned no response.")
            else:
                self.reply_ready.emit(answer.strip())

        except Exception as exc:
            if self.cancel_event.is_set():
                self.cancelled.emit()
            else:
                self.error.emit(str(exc))
        finally:
            if self.response is not None:
                try:
                    self.response.close()
                except Exception:
                    pass


class PrimWindow(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("PRIM")
        self.setFixedSize(1120, 620)
        self.worker = None
        self.message_queue = []
        self.active_request = None
        self.resume_request = None
        self.selected_image = None
        self.saved_memory = load_memory()
        self.settings_file = MEMORY_DIR / "am_settings.json"
        try:
            self.ui_settings = json.loads(
                self.settings_file.read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError):
            self.ui_settings = {}
        default_colors = {
            "important": "#ff3038",
            "technical": "#46c8ff",
            "success": "#50d890",
            "caution": "#ffd166",
            "detail": "#b6a0ff"
        }
        saved_colors = self.ui_settings.get("reply_colors", {})
        if not isinstance(saved_colors, dict):
            saved_colors = {}
        self.reply_colors = {**default_colors, **saved_colors}
        self.selected_model = str(self.ui_settings.get("selected_model", ""))
        self.selected_projector = str(self.ui_settings.get("selected_projector", ""))
        self.model_server_pid_file = MEMORY_DIR / "llama-server.pid"
        self.important_color = self.reply_colors["important"]
        (MEMORY_DIR / "color_debug.log").open("a", encoding="utf-8").write(
            "LOAD " + str(self.settings_file.resolve()) + " " +
            json.dumps(self.reply_colors) + "\\n"
        )



        self.system_message = {
            "role": "system",
            "content": (
                "You are PRIM, a helpful personal AI assistant running locally. "
                "Be clear, practical and concise. Highlight genuinely important "
                "points by starting their line with IMPORTANT:, KEY POINT:, "
                "WARNING:, or NOTE:. Do not overuse these labels."
            )
        }
        self.session_records = []
        self.current_session_id = None
        self._initialize_sessions()
        self.messages = [self.system_message] + self._load_current_session()


        self.setWindowFlags(
            Qt.WindowType.Window |
            Qt.WindowType.FramelessWindowHint
        )
        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground, True
        )
        self.setStyleSheet("background: transparent;")

        main = QVBoxLayout(self)
        main.setContentsMargins(20, 18, 20, 18)

        # One unified AM terminal.
        panel = QWidget()
        panel.setStyleSheet("""
            QWidget {
                background-color: rgba(14, 16, 22, 205);
                border: 1px solid rgba(255, 255, 255, 40);
                border-radius: 18px;
            }
        """)

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(14, 10, 14, 14)
        panel_layout.setSpacing(8)

        # CHATGPT-STYLE SESSION SIDEBAR
        self.session_sidebar = QWidget()
        self.session_sidebar.setFixedWidth(220)
        self.session_sidebar.setStyleSheet("""
            QWidget {
                background: rgba(10, 12, 18, 225);
                border: 1px solid rgba(255, 255, 255, 30);
                border-radius: 14px;
            }
            QPushButton {
                color: white;
                background: rgba(255, 255, 255, 13);
                border: 1px solid rgba(255, 255, 255, 35);
                border-radius: 8px;
                padding: 9px;
                text-align: left;
            }
            QPushButton:hover {
                background: rgba(255, 32, 32, 75);
            }
            QListWidget {
                color: #eeeeee;
                background: transparent;
                border: none;
                outline: none;
            }
            QListWidget::item {
                padding: 10px 7px;
                border-radius: 7px;
            }
            QListWidget::item:selected {
                background: transparent;
                border: none;
            }
        """)
        sidebar_layout = QVBoxLayout(self.session_sidebar)
        sidebar_layout.setContentsMargins(10, 12, 10, 10)
        sidebar_layout.setSpacing(8)

        self.new_session_button = QPushButton("+  New Chat")
        self.new_session_button.clicked.connect(self.create_new_session)
        sidebar_layout.addWidget(self.new_session_button)

        self.session_list = QListWidget()
        self.session_list.setSpacing(4)
        self.session_list.currentRowChanged.connect(self._session_row_changed)
        sidebar_layout.addWidget(self.session_list, 1)

        self.settings_button = QPushButton("⚙  Settings")
        self.settings_button.clicked.connect(self.open_settings)
        sidebar_layout.addWidget(self.settings_button)

        # NEON P TITLE BAR
        title_bar = QWidget()
        title_bar.setFixedHeight(38)
        title_bar.setStyleSheet("background: transparent; border: none;")
        title_layout = QHBoxLayout(title_bar)
        title_layout.setContentsMargins(5, 0, 2, 0)
        title_layout.setSpacing(8)

        self.neon_p = QLabel("P")
        self.neon_p.setFixedSize(25, 30)
        self.neon_p.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.neon_p.setStyleSheet("""
            QLabel {
                color: #ff2020;
                background: transparent;
                border: none;
                font-size: 23px;
                font-weight: 900;
            }
        """)
        title_layout.addWidget(self.neon_p)

        title_text = QLabel("PRITAM")
        title_text.setStyleSheet(
            "color: rgba(255,255,255,190); font-size: 12px;"
            "font-weight: bold; background: transparent;"
        )
        title_layout.addWidget(title_text)

        self.sidebar_toggle = QPushButton("☰")
        self.sidebar_toggle.setFixedSize(30, 25)
        self.sidebar_toggle.setToolTip("Show or hide conversations")
        self.sidebar_toggle.setStyleSheet("""
            QPushButton {
                color: white;
                background: rgba(255, 255, 255, 15);
                border: 1px solid rgba(255, 255, 255, 35);
                border-radius: 7px;
            }
            QPushButton:hover {
                background: rgba(255, 32, 32, 100);
            }
        """)
        self.sidebar_toggle.clicked.connect(self.toggle_sidebar)
        title_layout.addWidget(self.sidebar_toggle)
        title_layout.addStretch(1)

        self.min_button = QPushButton("—")
        self.max_button = QPushButton("□")
        self.close_button = QPushButton("×")

        for button in (self.min_button, self.max_button, self.close_button):
            button.setFixedSize(25, 24)
            button.setStyleSheet("""
                QPushButton {
                    color: rgba(255,255,255,210);
                    background: rgba(255,255,255,16);
                    border: 1px solid rgba(255,255,255,35);
                    border-radius: 7px;
                    font-size: 17px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background: rgba(255,32,32,110);
                    color: white;
                }
            """)
            title_layout.addWidget(button)

        self.min_button.clicked.connect(self.showMinimized)
        self.max_button.clicked.connect(self.toggle_maximize)
        self.close_button.clicked.connect(self.close)

        self._drag_position = None
        for widget in (title_bar, title_text, self.neon_p):
            widget.installEventFilter(self)

        panel_layout.addWidget(title_bar)

        # HEART is now inside the AM terminal.
        self.orb_view = QWebEngineView()
        self.orb_view.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.orb_view.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)
        self.orb_view.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground, True
        )
        self.orb_view.setStyleSheet(
            "background: transparent; border: none;"
        )
        self.orb_view.page().setBackgroundColor(QColor(0, 0, 0, 0))
        self.orb_view.settings().setAttribute(
            QWebEngineSettings.WebAttribute.WebGLEnabled, True
        )
        self.orb_view.setFixedSize(170, 170)
        panel_layout.addWidget(
            self.orb_view, 0, Qt.AlignmentFlag.AlignHCenter
        )


        self.chat_output = QPlainTextEdit()
        self.chat_output.setReadOnly(True)
        self.chat_output.setFont(QFont("Sans Serif", 10))
        self.chat_output.setStyleSheet("""
            QPlainTextEdit {
                color: #eeeeee;
                background: transparent;
                border: none;
                padding: 5px;
                selection-background-color: rgba(255, 32, 32, 120);
            }
        """)
        if self.messages[1:]:
            self.chat_output.setPlainText("PRIM conversation history restored.\n")
            for item in self.messages[1:]:
                if item["role"] == "assistant":
                    self.append_colored_reply(item["content"])
                elif item["role"] == "user":
                    self.chat_output.appendPlainText(f"YOU: {item['content']}\n")
        else:
            self.chat_output.setPlainText(
                "PRIM is ready.\nLocal Qwen connection: 127.0.0.1:8080\n"
            )
        panel_layout.addWidget(self.chat_output, 1)

        input_row = QHBoxLayout()
        input_row.setSpacing(8)

        self.image_button = QPushButton("＋")
        self.image_button.setFixedSize(44, 44)
        self.image_button.setToolTip("Attach an image")
        self.image_button.setStyleSheet("""
            QPushButton {
                color: white;
                background: rgba(255, 255, 255, 18);
                border: 1px solid rgba(255, 255, 255, 45);
                border-radius: 10px;
                font-size: 25px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: rgba(255, 32, 32, 100);
            }
        """)
        self.image_button.clicked.connect(self.choose_image)
        input_row.addWidget(self.image_button)

        self.chat_input = QLineEdit()
        self.chat_input.setPlaceholderText("Message PRIM...")
        self.chat_input.setFont(QFont("Sans Serif", 10))
        self.chat_input.setStyleSheet("""
            QLineEdit {
                color: #ffffff;
                background: rgba(255, 255, 255, 12);
                border: 1px solid rgba(255, 255, 255, 45);
                border-radius: 9px;
                padding: 12px;
            }
            QLineEdit:focus {
                border: 1px solid rgba(255, 32, 32, 170);
            }
            QLineEdit:disabled {
                color: #888888;
            }
        """)
        # SLASH COMMAND AUTOCOMPLETE
        command_items = [
            ("/help", "Show available commands"),
            ("/restart", "Restart PRIM application"),
            ("/colors", "View and change text colors"),
            ("/colors red", "Set important text to neon red"),
            ("/colors blue", "Set important text to blue"),
            ("/colors green", "Set important text to green"),
            ("/colors purple", "Set important text to purple"),
            ("/colors reset", "Restore default neon red"),
            ("/colors important red", "Change important text"),
            ("/colors technical blue", "Change technical text"),
            ("/colors success green", "Change success text"),
            ("/colors caution yellow", "Change caution text"),
            ("/colors detail purple", "Change extra-detail text"),
            ("/clear", "Clear conversation history"),
            ("/new", "Start a new conversation"),
            ("/stop", "Stop the current response"),
            ("/memory", "List saved memories"),
            ("/memory add ", "Save a memory"),
            ("/memory search ", "Search saved memories"),
            ("/memory delete ", "Delete memory by number"),
            ("/queue", "Show pending messages"),
            ("/queue clear", "Clear pending messages"),
        ]

        command_model = QStandardItemModel(self)
        for command, description in command_items:
            item = QStandardItem(command)
            item.setToolTip(description)
            command_model.appendRow(item)

        self.command_completer = QCompleter(command_model, self)
        self.command_completer.setCaseSensitivity(
            Qt.CaseSensitivity.CaseInsensitive
        )
        self.command_completer.setCompletionMode(
            QCompleter.CompletionMode.PopupCompletion
        )
        self.command_completer.setMaxVisibleItems(8)
        self.command_completer.setWidget(self.chat_input)
        self.chat_input.setCompleter(self.command_completer)

        self.chat_input.returnPressed.connect(self.send_chat)
        input_row.addWidget(self.chat_input, 1)

        self.stop_button = QPushButton("■")
        self.stop_button.setFixedSize(44, 44)
        self.stop_button.setToolTip("Stop PRIM response")
        self.stop_button.setStyleSheet("""
            QPushButton {
                color: white;
                background: rgba(255, 32, 32, 190);
                border: 1px solid rgba(255, 80, 80, 220);
                border-radius: 10px;
                font-size: 19px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: rgba(220, 20, 20, 240);
            }
            QPushButton:disabled {
                color: #999999;
                background: rgba(100, 100, 100, 80);
            }
        """)
        self.stop_button.clicked.connect(self.stop_chat)
        self.stop_button.hide()
        input_row.addWidget(self.stop_button)

        panel_layout.addLayout(input_row)

        # Draggable Settings panel stays inside the main PRIM terminal.
        self.settings_panel = QWidget(panel)
        self.settings_panel.setObjectName("primSettingsPanel")
        self.settings_panel.setFixedSize(560, 390)
        self.settings_panel.setStyleSheet("""
            QWidget#primSettingsPanel {
                background: rgba(18, 21, 29, 250);
                border: 1px solid rgba(255, 48, 56, 150);
                border-radius: 14px;
            }
            QWidget#primSettingsPanel QLabel {
                color: #eeeeee;
                background: transparent;
                border: none;
            }
            QWidget#primSettingsPanel QPushButton {
                color: white;
                background: rgba(255,255,255,13);
                border: 1px solid rgba(255,255,255,40);
                border-radius: 8px;
                padding: 9px;
                text-align: left;
            }
            QWidget#primSettingsPanel QPushButton:hover {
                background: rgba(255,32,48,85);
            }
            QWidget#primSettingsPanel QPlainTextEdit {
                color: #dddddd;
                background: rgba(0,0,0,65);
                border: 1px solid rgba(255,255,255,25);
                border-radius: 8px;
                padding: 7px;
            }
        """)
        settings_layout = QVBoxLayout(self.settings_panel)
        settings_layout.setContentsMargins(14, 12, 14, 14)
        settings_layout.setSpacing(9)

        settings_header = QWidget(self.settings_panel)
        settings_header.setFixedHeight(34)
        settings_header.setStyleSheet("background: transparent; border: none;")
        settings_header_layout = QHBoxLayout(settings_header)
        settings_header_layout.setContentsMargins(2, 0, 0, 0)
        settings_title = QLabel("PRIM SETTINGS")
        settings_title.setStyleSheet("font-size: 13px; font-weight: bold; color: #ff5058;")
        settings_header_layout.addWidget(settings_title)
        settings_header_layout.addStretch(1)
        settings_close = QPushButton("×")
        settings_close.setFixedSize(28, 27)
        settings_close.clicked.connect(self.settings_panel.hide)
        settings_header_layout.addWidget(settings_close)
        settings_layout.addWidget(settings_header)
        self.settings_drag_header = settings_header
        self.settings_drag_title = settings_title
        for drag_widget in (settings_header, settings_title):
            drag_widget.installEventFilter(self)
        self._settings_drag_offset = None

        self.settings_model_status = QLabel()
        self.settings_model_status.setWordWrap(True)
        settings_layout.addWidget(self.settings_model_status)

        self.settings_main_button = QPushButton("AI Main Model — Choose GGUF file")
        self.settings_main_button.clicked.connect(
            lambda: self._choose_setting_model("selected_model")
        )
        settings_layout.addWidget(self.settings_main_button)
        self.settings_projector_button = QPushButton("Projection Model — Choose GGUF file")
        self.settings_projector_button.clicked.connect(
            lambda: self._choose_setting_model("selected_projector")
        )
        settings_layout.addWidget(self.settings_projector_button)
        self.settings_pc_button = QPushButton("PC Information")
        self.settings_pc_button.clicked.connect(self._show_pc_information)
        settings_layout.addWidget(self.settings_pc_button)

        self.settings_info = QPlainTextEdit()
        self.settings_info.setReadOnly(True)
        self.settings_info.setPlainText("Drag this Settings panel by its top bar.\nChoose a model or view PC Information.")
        settings_layout.addWidget(self.settings_info, 1)
        self.settings_panel.hide()

        # Separate draggable PC Information view inside the main PRIM terminal.
        self.pc_info_panel = QWidget(panel)
        self.pc_info_panel.setObjectName("primPCInfoPanel")
        self.pc_info_panel.setFixedSize(560, 390)
        self.pc_info_panel.setStyleSheet("""
            QWidget#primPCInfoPanel {
                background: rgba(18, 21, 29, 250);
                border: 1px solid rgba(255, 48, 56, 150);
                border-radius: 14px;
            }
            QWidget#primPCInfoPanel QLabel {
                color: #eeeeee;
                background: transparent;
                border: none;
            }
            QWidget#primPCInfoPanel QPushButton {
                color: white;
                background: rgba(255,255,255,13);
                border: 1px solid rgba(255,255,255,40);
                border-radius: 8px;
                padding: 7px 10px;
            }
            QWidget#primPCInfoPanel QPushButton:hover {
                background: rgba(255,32,48,85);
            }
            QWidget#primPCInfoPanel QPlainTextEdit {
                color: #dddddd;
                background: rgba(0,0,0,65);
                border: 1px solid rgba(255,255,255,25);
                border-radius: 8px;
                padding: 9px;
            }
        """)
        pc_info_layout = QVBoxLayout(self.pc_info_panel)
        pc_info_layout.setContentsMargins(14, 12, 14, 14)
        pc_info_layout.setSpacing(9)

        pc_info_header = QWidget(self.pc_info_panel)
        pc_info_header.setFixedHeight(34)
        pc_info_header.setStyleSheet("background: transparent; border: none;")
        pc_info_header_layout = QHBoxLayout(pc_info_header)
        pc_info_header_layout.setContentsMargins(2, 0, 0, 0)
        self.pc_info_back_button = QPushButton("← Back")
        self.pc_info_back_button.clicked.connect(self._back_to_settings)
        pc_info_header_layout.addWidget(self.pc_info_back_button)
        self.pc_info_drag_title = QLabel("PC / SYSTEM INFORMATION")
        self.pc_info_drag_title.setStyleSheet(
            "font-size: 13px; font-weight: bold; color: #ff5058;"
        )
        pc_info_header_layout.addWidget(self.pc_info_drag_title)
        pc_info_header_layout.addStretch(1)
        pc_info_close = QPushButton("×")
        pc_info_close.setFixedSize(28, 27)
        pc_info_close.clicked.connect(self.pc_info_panel.hide)
        pc_info_header_layout.addWidget(pc_info_close)
        pc_info_layout.addWidget(pc_info_header)
        self.pc_info_drag_header = pc_info_header
        for drag_widget in (pc_info_header, self.pc_info_drag_title):
            drag_widget.installEventFilter(self)

        self.pc_info_text = QPlainTextEdit()
        self.pc_info_text.setReadOnly(True)
        pc_info_layout.addWidget(self.pc_info_text, 1)
        self.pc_info_panel.hide()

        self.main_panel = panel

        content_row = QHBoxLayout()
        content_row.setSpacing(10)
        content_row.addWidget(self.session_sidebar)
        content_row.addWidget(panel, 1)
        main.addLayout(content_row, 1)
        self.refresh_session_list()

        self.orb_view.setUrl(
            QUrl(f"http://127.0.0.1:{port}/prim.html")
        )

        for item in self.messages[1:]:
            pass


    def _session_file(self, session_id):
        return SESSIONS_DIR / f"{session_id}.json"

    def _save_session_index(self):
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)
        data = {
            "current_session": self.current_session_id,
            "sessions": self.session_records
        }
        temp = SESSION_INDEX_FILE.with_suffix(".json.tmp")
        temp.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
        temp.replace(SESSION_INDEX_FILE)

    def _initialize_sessions(self):
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
        try:
            data = json.loads(SESSION_INDEX_FILE.read_text(encoding="utf-8"))
            records = data.get("sessions", []) if isinstance(data, dict) else []
            if isinstance(records, list):
                for record in records:
                    if not isinstance(record, dict):
                        continue
                    sid = record.get("id")
                    try:
                        uuid.UUID(hex=str(sid))
                    except (ValueError, TypeError, AttributeError):
                        continue
                    if self._session_file(sid).is_file():
                        self.session_records.append({
                            "id": sid,
                            "title": str(record.get("title") or "New Chat")[:80],
                            "updated_at": str(record.get("updated_at") or "")
                        })
            current = data.get("current_session") if isinstance(data, dict) else None
            if any(item["id"] == current for item in self.session_records):
                self.current_session_id = current
        except (OSError, json.JSONDecodeError):
            pass

        if not self.session_records:
            sid = uuid.uuid4().hex
            self.current_session_id = sid
            self.session_records = [{
                "id": sid,
                "title": "New Chat",
                "updated_at": datetime.now().astimezone().isoformat()
            }]
            # Migrate the old conversation into the first session.
            old_messages = load_history()
            self._write_session_file(sid, old_messages)
        elif self.current_session_id is None:
            self.current_session_id = self.session_records[0]["id"]

        self._save_session_index()

    def _write_session_file(self, session_id, messages):
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
        clean = [
            {"role": item["role"], "content": item["content"]}
            for item in messages
            if isinstance(item, dict)
            and item.get("role") in ("user", "assistant")
            and isinstance(item.get("content"), str)
        ]
        path = self._session_file(session_id)
        temp = path.with_suffix(".json.tmp")
        temp.write_text(
            json.dumps(clean, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
        temp.replace(path)

    def _load_current_session(self):
        try:
            data = json.loads(
                self._session_file(self.current_session_id).read_text(
                    encoding="utf-8"
                )
            )
            if isinstance(data, list):
                return [
                    item for item in data
                    if isinstance(item, dict)
                    and item.get("role") in ("user", "assistant")
                    and isinstance(item.get("content"), str)
                ]
        except (OSError, json.JSONDecodeError, TypeError):
            pass
        return []

    def _set_current_session_title(self, title):
        for record in self.session_records:
            if record["id"] == self.current_session_id:
                record["title"] = title[:80]
                record["updated_at"] = datetime.now().astimezone().isoformat()
                break
        self._save_session_index()
        if hasattr(self, "session_list"):
            self.refresh_session_list()

    def _save_session_messages(self):
        if not self.current_session_id:
            return
        self._write_session_file(self.current_session_id, self.messages[1:])

        first_user = next(
            (
                item["content"].strip()
                for item in self.messages[1:]
                if item.get("role") == "user"
                and isinstance(item.get("content"), str)
                and item["content"].strip()
            ),
            ""
        )
        record = next(
            (item for item in self.session_records
             if item["id"] == self.current_session_id),
            None
        )
        if record:
            if first_user and record["title"] == "New Chat":
                title = " ".join(first_user.split())
                record["title"] = (
                    title if len(title) <= 42 else title[:39].rstrip() + "..."
                )
            record["updated_at"] = datetime.now().astimezone().isoformat()
        self._save_session_index()
        if hasattr(self, "session_list"):
            self.refresh_session_list()

    def refresh_session_list(self):
        if not hasattr(self, "session_list"):
            return

        self.session_list.blockSignals(True)
        self.session_list.clear()

        for index, record in enumerate(self.session_records):
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, record["id"])
            item.setToolTip(record["title"])
            self.session_list.addItem(item)

            row = QWidget()
            row.setMinimumHeight(44)
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(5, 2, 4, 2)
            row_layout.setSpacing(3)

            is_current = record["id"] == self.current_session_id
            if is_current:
                row.setStyleSheet("""
                    QWidget {
                        background: rgba(255, 32, 48, 48);
                        border: 1px solid #ff3038;
                        border-radius: 9px;
                    }
                """)
            else:
                row.setStyleSheet("""
                    QWidget {
                        background: rgba(255,255,255,7);
                        border: 1px solid rgba(255,255,255,22);
                        border-radius: 9px;
                    }
                """)

            title_button = QPushButton(record["title"])
            title_button.setMinimumHeight(38)
            title_button.setToolTip(record["title"])
            title_button.setStyleSheet("""
                QPushButton {
                    color: %s;
                    background: transparent;
                    border: none;
                    padding: 7px 4px;
                    text-align: left;
                    font-size: 12px;
                    font-weight: %s;
                }
                QPushButton:hover {
                    background: rgba(255,255,255,18);
                }
            """ % ("#ffffff" if is_current else "#c5c7d0",
                   "bold" if is_current else "normal"))
            title_button.clicked.connect(
                lambda checked=False, r=index:
                    self.session_list.setCurrentRow(r)
            )
            row_layout.addWidget(title_button, 1)

            menu_button = QPushButton("⋯")
            menu_button.setFixedSize(30, 30)
            menu_button.setToolTip("Conversation options")
            menu_button.setStyleSheet("""
                QPushButton {
                    color: rgba(255,255,255,210);
                    background: transparent;
                    border: none;
                    border-radius: 7px;
                    font-size: 21px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    color: white;
                    background: rgba(255,32,32,100);
                }
            """)
            session_id = record["id"]
            menu_button.clicked.connect(
                lambda checked=False, sid=session_id, btn=menu_button:
                    self._show_session_menu(sid, btn)
            )
            row_layout.addWidget(menu_button)

            self.session_list.setItemWidget(item, row)
            item.setSizeHint(row.sizeHint())

            if record["id"] == self.current_session_id:
                self.session_list.setCurrentRow(index)

        self.session_list.blockSignals(False)

    def _show_session_menu(self, session_id, button):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background: #171a22;
                color: white;
                border: 1px solid rgba(255,255,255,55);
                padding: 5px;
            }
            QMenu::item {
                padding: 7px 25px 7px 12px;
                border-radius: 5px;
            }
            QMenu::item:selected {
                background: rgba(255,32,32,110);
            }
        """)
        rename_action = menu.addAction("Rename")
        delete_action = menu.addAction("Delete")
        chosen = menu.exec(button.mapToGlobal(button.rect().bottomLeft()))

        if chosen == rename_action:
            self.rename_session(session_id)
        elif chosen == delete_action:
            self.delete_session(session_id)

    def _render_current_session(self):
        self.messages = [self.system_message] + self._load_current_session()
        self.chat_output.clear()
        if not self.messages[1:]:
            self.chat_output.setPlainText("PRIM is ready.\\n")
            return
        self.chat_output.setPlainText("PRIM conversation restored.\\n")
        for item in self.messages[1:]:
            if item["role"] == "assistant":
                self.append_colored_reply(item["content"])
            elif item["role"] == "user":
                self.chat_output.appendPlainText(f"YOU: {item['content']}\\n")

    def _session_row_changed(self, row):
        item = self.session_list.item(row)
        if item is None:
            return
        session_id = item.data(Qt.ItemDataRole.UserRole)
        if session_id == self.current_session_id:
            return
        if self.worker is not None or self.message_queue:
            self.refresh_session_list()
            self.chat_output.appendPlainText(
                "PRIM: Finish or stop pending messages before switching chats.\\n"
            )
            return
        self._save_session_messages()
        self.current_session_id = session_id
        self._save_session_index()
        self._render_current_session()
        self.refresh_session_list()

    def create_new_session(self):
        if self.worker is not None or self.message_queue:
            self.chat_output.appendPlainText(
                "PRIM: Finish or stop pending messages before creating a new chat.\\n"
            )
            return
        self._save_session_messages()
        sid = uuid.uuid4().hex
        self.current_session_id = sid
        self.session_records.insert(0, {
            "id": sid,
            "title": "New Chat",
            "updated_at": datetime.now().astimezone().isoformat()
        })
        self.messages = [self.system_message]
        self._write_session_file(sid, [])
        self._save_session_index()
        self.refresh_session_list()
        self.chat_output.clear()
        self.chat_output.setPlainText("New chat started.\\n")
        self.chat_input.setFocus()

    def rename_session(self, session_id):
        record = next(
            (item for item in self.session_records if item["id"] == session_id),
            None
        )
        if not record:
            return

        title, accepted = QInputDialog.getText(
            self, "Rename conversation", "Conversation name:",
            QLineEdit.EchoMode.Normal, record["title"]
        )
        if accepted and title.strip():
            record["title"] = title.strip()[:80]
            record["updated_at"] = datetime.now().astimezone().isoformat()
            self._save_session_index()
            self.refresh_session_list()

    def delete_session(self, session_id):
        if self.worker is not None or self.message_queue:
            self.chat_output.appendPlainText(
                "PRIM: Finish or stop pending messages before deleting a chat.\\n"
            )
            return

        record = next(
            (item for item in self.session_records if item["id"] == session_id),
            None
        )
        if not record:
            return

        answer = QMessageBox.question(
            self, "Delete conversation",
            f'Delete "{record["title"]}" permanently?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if answer != QMessageBox.StandardButton.Yes:
            return

        was_current = session_id == self.current_session_id
        self.session_records = [
            item for item in self.session_records if item["id"] != session_id
        ]
        try:
            self._session_file(session_id).unlink(missing_ok=True)
        except OSError as exc:
            self.chat_output.appendPlainText(
                f"PRIM: Could not delete session file: {exc}\\n"
            )
            return

        if was_current:
            if self.session_records:
                self.current_session_id = self.session_records[0]["id"]
                self._save_session_index()
                self._render_current_session()
            else:
                self.current_session_id = None
                self._save_session_index()
                self.create_new_session()
        else:
            self._save_session_index()

        self.refresh_session_list()

    def _model_files(self):
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        return sorted((p for p in MODEL_DIR.glob('*.gguf') if 'mmproj' not in p.name.lower() and p.is_file()), key=lambda p: p.name.lower())

    def _managed_server_pid(self):
        try:
            pid = int(self.model_server_pid_file.read_text(encoding='utf-8').strip())
            cmdline = Path('/proc/' + str(pid) + '/cmdline').read_bytes().replace(bytes([0]), b' ').decode('utf-8', errors='ignore')
            if 'llama-server' in cmdline and str(LLAMA_SERVER_BIN) in cmdline:
                return pid
        except (OSError, ValueError):
            pass
        return None

    def _stop_managed_model_server(self):
        pid = self._managed_server_pid()
        if pid is None:
            self.model_server_pid_file.unlink(missing_ok=True)
            return
        try:
            os.kill(pid, signal.SIGTERM)
            for _ in range(10):
                if not Path('/proc/' + str(pid)).exists():
                    break
                time.sleep(0.5)
            else:
                os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        except OSError as exc:
            self.chat_output.appendPlainText('PRIM: Could not stop previous model server: ' + str(exc) + '\n')
        self.model_server_pid_file.unlink(missing_ok=True)

    def _start_model_server(self, model_path):
        if not LLAMA_SERVER_BIN.is_file() or not os.access(LLAMA_SERVER_BIN, os.X_OK):
            QMessageBox.warning(self, 'Model server not found', 'Could not find executable llama-server at:\n' + str(LLAMA_SERVER_BIN))
            return False
        if not model_path.is_file():
            QMessageBox.warning(self, 'Model not found', 'Model file is missing:\n' + str(model_path))
            return False
        projector_path = None
        if self.selected_projector.strip():
            projector_path = Path(self.selected_projector).expanduser()
            if not projector_path.is_absolute():
                projector_path = MODEL_DIR / projector_path
            if not projector_path.is_file():
                QMessageBox.warning(self, 'Projection model not found', 'Selected projection model is missing:\n' + str(projector_path))
                return False
            projector_path = projector_path.resolve()
        try:
            with urllib.request.urlopen(AI_URL.rsplit('/', 2)[0] + '/models', timeout=1):
                if self._managed_server_pid() is None:
                    QMessageBox.warning(self, 'AI server already running', 'Another AI server is already using 127.0.0.1:8080. PRIM will not stop a server it did not start. Stop that server first, then choose the model again.')
                    return False
        except Exception:
            pass
        self._stop_managed_model_server()
        command = [str(LLAMA_SERVER_BIN), '--model', str(model_path), '--host', '127.0.0.1', '--port', '8080', '-c', '8192', '-t', '4', '-tb', '4', '-b', '512', '-ub', '128', '--parallel', '1', '--jinja']
        if projector_path is not None:
            command.extend(['--mmproj', str(projector_path)])
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)
        log_file = (MEMORY_DIR / 'llama-server.log').open('ab')
        try:
            process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log_file, stderr=subprocess.STDOUT, start_new_session=True)
        except OSError as exc:
            log_file.close()
            QMessageBox.critical(self, 'Could not start model', str(exc))
            return False
        log_file.close()
        self.model_server_pid_file.write_text(str(process.pid), encoding='utf-8')
        self.chat_output.appendPlainText('PRIM: Starting AI model ' + model_path.name + ((' with projection model ' + projector_path.name) if projector_path else '') + '.\nServer log: ' + str(MEMORY_DIR / 'llama-server.log') + '\n')
        return True

    def start_saved_model(self):
        saved = self.selected_model.strip()
        if not saved:
            models = self._model_files()
            if not models:
                self.chat_output.appendPlainText('PRIM: Choose an AI main model in Settings.\\n')
                return
            selected = models[0]
            self.selected_model = str(selected.resolve())
            self.ui_settings['selected_model'] = self.selected_model
            self.save_ui_settings()
        else:
            selected = Path(saved).expanduser()
            if not selected.is_absolute():
                selected = MODEL_DIR / selected
        if not selected.is_file():
            self.chat_output.appendPlainText('PRIM: Saved AI main model not found: ' + str(selected) + '\\nChoose it again in Settings.\\n')
            return
        selected = selected.resolve()
        if self.selected_projector.strip():
            projector = Path(self.selected_projector).expanduser()
            if not projector.is_absolute():
                projector = MODEL_DIR / projector
            if not projector.is_file():
                self.chat_output.appendPlainText('PRIM: Saved projection model not found: ' + str(projector) + '\\nChoose it again in Settings.\\n')
                return
            self.selected_projector = str(projector.resolve())
        pid = self._managed_server_pid()
        if pid is not None:
            try:
                cmdline = Path('/proc/' + str(pid) + '/cmdline').read_bytes().decode('utf-8', errors='ignore')
                expected_projector = self.selected_projector
                if str(selected) in cmdline and (not expected_projector or expected_projector in cmdline):
                    return
            except OSError:
                pass
        self._start_model_server(selected)

    def _pc_information(self):
        def read_os_release():
            try:
                values = {}
                for line in Path('/etc/os-release').read_text(encoding='utf-8').splitlines():
                    if '=' in line:
                        key, value = line.split('=', 1)
                        values[key] = value.strip().strip('"')
                return values.get('PRETTY_NAME', platform.platform())
            except OSError:
                return platform.platform()

        def memory_total():
            try:
                for line in Path('/proc/meminfo').read_text().splitlines():
                    if line.startswith('MemTotal:'):
                        return f"{int(line.split()[1]) // 1024} MB"
            except (OSError, ValueError, IndexError):
                pass
            return "Unavailable"

        def disk_info(path):
            try:
                usage = shutil.disk_usage(path)
                return f"{usage.free // (1024 ** 3)} GB free / {usage.total // (1024 ** 3)} GB total"
            except OSError:
                return "Unavailable"

        cpu = platform.processor() or "Not reported by OS"
        try:
            for line in Path('/proc/cpuinfo').read_text(errors='ignore').splitlines():
                if line.lower().startswith('model name'):
                    cpu = line.split(':', 1)[1].strip()
                    break
        except OSError:
            pass

        return (
            "PC / SYSTEM INFORMATION\n"
            "Operating system: " + read_os_release() + "\n"
            "Kernel: " + platform.release() + "\n"
            "Architecture: " + platform.machine() + "\n"
            "CPU: " + cpu + "\n"
            "Logical CPU cores: " + str(os.cpu_count() or "Unknown") + "\n"
            "Installed RAM: " + memory_total() + "\n"
            "Home disk: " + disk_info(str(Path.home())) + "\n"
            "Root disk: " + disk_info('/') + "\n"
            "Python: " + platform.python_version() + "\n"
            "llama-server: " + str(LLAMA_SERVER_BIN) + "\n"
            "AI server endpoint: 127.0.0.1:8080\n\n"
            "SELECTED MODELS\n"
            "AI Main Model: " + (self.selected_model or "Not selected") + "\n"
            "Projection Model: " + (self.selected_projector or "Not selected")
        )

    def _refresh_settings_status(self):
        self.settings_model_status.setText(
            "AI Main Model: " + (self.selected_model or "Not selected")
            + "\nProjection Model: " + (self.selected_projector or "Not selected")
        )

    def open_settings(self):
        self._refresh_settings_status()
        self.settings_info.setPlainText(
            "Drag this Settings panel by its top bar.\n"
            "Choose a model or view PC Information."
        )
        x = max(0, (self.main_panel.width() - self.settings_panel.width()) // 2)
        y = max(48, (self.main_panel.height() - self.settings_panel.height()) // 2)
        self.settings_panel.move(x, y)
        self.settings_panel.show()
        self.settings_panel.raise_()

    def _show_pc_information(self):
        self.pc_info_text.setPlainText(self._pc_information())
        self.settings_panel.hide()
        self.pc_info_panel.move(self.settings_panel.pos())
        self.pc_info_panel.show()
        self.pc_info_panel.raise_()

    def _back_to_settings(self):
        self.pc_info_panel.hide()
        self.settings_panel.show()
        self.settings_panel.raise_()

    def _choose_setting_model(self, setting_key):
        if setting_key == "selected_model":
            current = self.selected_model
            title = "Choose AI main model"
        else:
            current = self.selected_projector
            title = "Choose projection model (mmproj)"

        if current and not Path(current).is_absolute():
            current = str(MODEL_DIR / current)
        start_dir = (
            str(Path(current).expanduser().parent)
            if current else str(Path.home())
        )
        # Use a normal, compact Qt window instead of the desktop's
        # native file picker, which may open maximized on some Linux desktops.
        dialog = QFileDialog(self, title, start_dir)
        dialog.setOption(QFileDialog.Option.DontUseNativeDialog, True)
        dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
        dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptOpen)
        dialog.setNameFilter("GGUF model files (*.gguf);;All files (*)")
        dialog.setWindowModality(Qt.WindowModality.WindowModal)
        dialog.setSizeGripEnabled(True)
        dialog.resize(760, 520)
        dialog.setWindowState(Qt.WindowState.WindowNoState)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        selected_files = dialog.selectedFiles()
        if not selected_files:
            return
        filename = selected_files[0]

        chosen_path = Path(filename).expanduser().resolve()
        if not chosen_path.is_file() or chosen_path.suffix.lower() != ".gguf":
            QMessageBox.warning(
                self.settings_panel, "Invalid model",
                "Please choose a valid .gguf model file."
            )
            return

        if setting_key == "selected_projector" and "mmproj" not in chosen_path.name.lower():
            answer = QMessageBox.question(
                self.settings_panel, "Confirm projection model",
                "The selected filename does not contain “mmproj”. Use it as the projection model anyway?"
            )
            if answer != QMessageBox.StandardButton.Yes:
                return

        if setting_key == "selected_model":
            self.selected_model = str(chosen_path)
            label = "AI main model"
        else:
            self.selected_projector = str(chosen_path)
            label = "projection model"

        self.ui_settings["selected_model"] = self.selected_model
        self.ui_settings["selected_projector"] = self.selected_projector
        self.save_ui_settings()
        self._refresh_settings_status()

        main_path = Path(self.selected_model).expanduser() if self.selected_model else None
        if main_path and not main_path.is_absolute():
            main_path = MODEL_DIR / main_path
        if main_path and main_path.is_file():
            if self._start_model_server(main_path.resolve()):
                self.settings_info.setPlainText(
                    "Saved " + label + ": " + chosen_path.name
                    + "\nThe selected model server has been started."
                )
        elif setting_key == "selected_projector":
            self.settings_info.setPlainText(
                "Projection model saved. Choose an AI main model to start PRIM."
            )

    def toggle_sidebar(self):
        self.session_sidebar.setVisible(not self.session_sidebar.isVisible())

    def eventFilter(self, watched, event):
        settings_header = getattr(self, "settings_drag_header", None)
        settings_title = getattr(self, "settings_drag_title", None)
        pc_info_header = getattr(self, "pc_info_drag_header", None)
        pc_info_title = getattr(self, "pc_info_drag_title", None)

        drag_panel = None
        if watched is settings_header or watched is settings_title:
            if settings_header is not None and settings_title is not None:
                drag_panel = getattr(self, "settings_panel", None)
        elif watched is pc_info_header or watched is pc_info_title:
            if pc_info_header is not None and pc_info_title is not None:
                drag_panel = getattr(self, "pc_info_panel", None)

        if drag_panel is not None:
            if event.type() == QEvent.Type.MouseButtonDblClick:
                return True
            if event.type() == QEvent.Type.MouseButtonPress:
                if event.button() == Qt.MouseButton.LeftButton:
                    self._settings_drag_offset = (
                        event.globalPosition().toPoint()
                        - drag_panel.mapToGlobal(QPoint(0, 0))
                    )
                    return False
            elif event.type() == QEvent.Type.MouseMove and self._settings_drag_offset is not None:
                global_pos = event.globalPosition().toPoint()
                new_pos = self.main_panel.mapFromGlobal(
                    global_pos - self._settings_drag_offset
                )
                max_x = max(0, self.main_panel.width() - drag_panel.width())
                max_y = max(0, self.main_panel.height() - drag_panel.height())
                drag_panel.move(
                    max(0, min(new_pos.x(), max_x)),
                    max(0, min(new_pos.y(), max_y))
                )
                return True
            elif event.type() == QEvent.Type.MouseButtonRelease:
                self._settings_drag_offset = None
                return True

        if event.type() == QEvent.Type.MouseButtonDblClick:
            if watched is not getattr(self, "neon_p", None):
                self.toggle_maximize()
                return True

        if event.type() == QEvent.Type.MouseButtonPress:
            if event.button() == Qt.MouseButton.LeftButton:
                if not self.isMaximized():
                    handle = self.windowHandle()
                    if handle:
                        handle.startSystemMove()
                return True

        return super().eventFilter(watched, event)

    def toggle_maximize(self):
        if self.isMaximized():
            self.showNormal()
            self.max_button.setText("□")
        else:
            self.showMaximized()
            self.max_button.setText("❐")

    def append_colored_reply(self, answer):
        cursor = self.chat_output.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)

        header = QTextCharFormat()
        header.setForeground(QColor(self.reply_colors["important"]))
        header.setFontWeight(QFont.Weight.Bold)

        cursor.insertBlock()
        cursor.insertText("PRIM: ", header)

        markers = {
            "important": ("IMPORTANT:", "KEY POINT:", "CRITICAL:"),
            "caution": ("WARNING:", "CAUTION:", "NOTE:"),
            "technical": ("TECHNICAL:", "CODE:", "TECH INFO:"),
            "success": ("SUCCESS:", "COMPLETED:", "RESULT:"),
            "detail": ("DETAIL:", "EXTRA:", "ADDITIONAL:")
        }

        for line in answer.splitlines():
            clean = line.strip().upper()
            category = next(
                (name for name, prefixes in markers.items()
                 if clean.startswith(prefixes)),
                None
            )

            fmt = QTextCharFormat()
            fmt.setForeground(QColor(
                self.reply_colors.get(category, "#eeeeee")
                if category else "#eeeeee"
            ))

            if category:
                fmt.setFontWeight(QFont.Weight.Bold)

            cursor.insertText(line, fmt)
            cursor.insertBlock()

        self.chat_output.setTextCursor(cursor)
        self.chat_output.ensureCursorVisible()

    def save_ui_settings(self):
        self.ui_settings["reply_colors"] = dict(self.reply_colors)
        self.ui_settings["important_color"] = self.reply_colors["important"]
        self.important_color = self.reply_colors["important"]
        self.settings_file.parent.mkdir(parents=True, exist_ok=True)
        temp_file = self.settings_file.with_suffix(".json.tmp")
        temp_file.write_text(
            json.dumps(self.ui_settings, indent=2),
            encoding="utf-8"
        )
        temp_file.replace(self.settings_file)
        (MEMORY_DIR / "color_debug.log").open("a", encoding="utf-8").write(
            "SAVE " + str(self.settings_file.resolve()) + " " +
            json.dumps(self.reply_colors) + "\\n"
        )

    def handle_command(self, command):
        parts = command.strip().split(maxsplit=1)
        name = parts[0].lower()
        argument = parts[1].strip().lower() if len(parts) > 1 else ""

        def show(message):
            self.chat_output.appendPlainText("PRIM: " + message + "\n")

        if name in ("/help", "/commands"):
            show(
                "AVAILABLE COMMANDS\\n"
                "/help — Show commands\\n"
                "/restart — Restart PRIM\\n"
                "/colors — Show color settings\\n"
                "/colors red|blue|green|purple — Change important-text color\\n"
                "/colors reset — Restore neon red\\n"
                "/clear — Clear visible chat\\n"
                "/new — Start a new conversation\\n"
                "/stop — Stop current response\\n"
                "/memory — List saved memories\n                /memory add TEXT — Save a memory\n                /memory search TEXT — Search memories\n                /memory delete NUMBER — Delete a memory" 
            )

        elif name == "/colors":
            palette = {
                "red": "#ff3038",
                "blue": "#46c8ff",
                "green": "#50d890",
                "yellow": "#ffd166",
                "purple": "#b6a0ff"
            }
            categories = (
                "important", "technical", "success", "caution", "detail"
            )

            if not argument:
                show("\\n".join(
                    f"{category}: {self.reply_colors[category]}"
                    for category in categories
                ) + "\\nUse /colors category color or /colors reset.")

            elif argument == "reset":
                self.reply_colors = {
                    "important": "#ff3038",
                    "technical": "#46c8ff",
                    "success": "#50d890",
                    "caution": "#ffd166",
                    "detail": "#b6a0ff"
                }
                self.important_color = self.reply_colors["important"]
                show("All reply colors restored to defaults.")

            else:
                parts = argument.split()

                if len(parts) == 1 and parts[0] in palette:
                    category, color = "important", parts[0]
                elif len(parts) == 2:
                    category, color = parts
                else:
                    show("Usage: /colors category color")
                    return

                if category not in categories or color not in palette:
                    show("Categories: important, technical, success, caution, detail. Colors: red, blue, green, yellow, purple.")
                    return

                self.reply_colors[category] = palette[color]
                self.important_color = self.reply_colors["important"]
                show(f"{category} color changed to {color}.")

            self.save_ui_settings()

        elif name == "/clear":
            if self.worker is not None or self.message_queue:
                show("Finish or stop pending messages before clearing this chat.")
                return
            self.messages = [self.system_message]
            self.chat_output.clear()
            self.chat_output.setPlainText("PRIM is ready.\n")
            self._save_session_messages()
            self._set_current_session_title("New Chat")
            show("Current chat cleared.")

        elif name == "/new":
            self.create_new_session()

        elif name == "/restart":
            self.save_ui_settings()
            show("Restarting PRIM...")
            if self.worker is not None and self.worker.isRunning():
                self.worker.cancel()
                self.worker.wait(5000)
            os.execv(sys.executable, [sys.executable] + sys.argv)

        elif name == "/stop":
            self.stop_chat()

        elif name == "/memory":
            facts = self.saved_memory.get("facts", [])
            if argument.startswith("add "):
                fact = argument[4:].strip()
                if not fact:
                    show("Usage: /memory add TEXT")
                else:
                    facts.append(fact)
                    save_memory(self.saved_memory)
                    show(f"Memory saved. Total: {len(facts)}")
            elif argument.startswith("search "):
                query = argument[7:].strip().lower()
                matches = [
                    (i, fact) for i, fact in enumerate(facts, 1)
                    if query and query in str(fact).lower()
                ]
                show("\\n".join(
                    f"{i}. {fact}" for i, fact in matches
                ) if matches else "No matching memories.")
            elif argument.startswith("delete "):
                try:
                    index = int(argument[7:].strip()) - 1
                    if index < 0 or index >= len(facts):
                        raise ValueError
                    removed = facts.pop(index)
                    save_memory(self.saved_memory)
                    show(f"Deleted memory: {removed}")
                except ValueError:
                    show("Usage: /memory delete NUMBER")
            elif facts:
                show("SAVED MEMORIES\\n" + "\\n".join(
                    f"{i}. {fact}" for i, fact in enumerate(facts, 1)
                ))
            else:
                show("No saved memories. Use /memory add TEXT.")


        elif name == "/queue":
            if argument == "clear":
                count = len(self.message_queue)
                self.message_queue.clear()
                show(f"Cleared {count} queued message(s).")
            else:
                show(f"Pending messages: {len(self.message_queue)}")

        else:
            show(f"Unknown command: {name}. Type /help to see available commands.")

    def choose_image(self):
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Choose an image for AM",
            str(Path.home()),
            "Images (*.png *.jpg *.jpeg *.webp *.bmp *.gif)"
        )
        if filename:
            self.selected_image = Path(filename)
            self.chat_input.setPlaceholderText(
                f"Image attached: {self.selected_image.name} — add a message..."
            )

    def send_chat(self):
        question = self.chat_input.text().strip()
        image_path = self.selected_image

        if question.startswith("/") and not image_path:
            self.chat_input.clear()
            self.handle_command(question)
            return

        if not question and not image_path:
            return

        if image_path:
            question = question or "Please analyze this image."

        self.chat_input.clear()
        self.selected_image = None
        self.chat_input.setPlaceholderText("Message PRIM...")

        if self.worker is not None:
            if len(self.message_queue) >= 20:
                self.chat_output.appendPlainText(
                    "PRIM: Queue is full (20 messages maximum).\\n"
                )
                return

            self.message_queue.append((question, image_path))
            self.chat_output.appendPlainText(
                f"YOU (queued #{len(self.message_queue)}): {question}"
                + (f" [Image: {image_path.name}]" if image_path else "")
                + "\n"
            )
            return

        self._start_chat_request(question, image_path)

    def _relevant_memories(self, question, limit=5):
        facts = self.saved_memory.get("facts", [])
        words = set(re.findall(r"\w+", question.lower()))
        ranked = []
        for fact in facts:
            fact = str(fact)
            fact_words = set(re.findall(r"\w+", fact.lower()))
            score = len(words & fact_words)
            if score:
                ranked.append((score, fact))
        ranked.sort(key=lambda item: item[0], reverse=True)
        return [fact for score, fact in ranked[:limit]]

    def _start_chat_request(self, question, image_path=None,
                            already_displayed=False):
        request_messages = [dict(self.messages[0])] + self.messages[1:][-12:]
        relevant = self._relevant_memories(question)
        if relevant:
            request_messages[0]["content"] = (
                str(request_messages[0].get("content", ""))
                + "\n\nUSER MEMORY (use only when relevant):\n"
                + "\n".join("- " + fact for fact in relevant)
            )
        user_message = {"role": "user", "content": question}

        if image_path:
            try:
                if not image_path.is_file():
                    raise ValueError("The selected image file no longer exists.")

                image_bytes = image_path.read_bytes()
                if not image_bytes:
                    raise ValueError("The selected image is empty.")
                if len(image_bytes) > 20 * 1024 * 1024:
                    raise ValueError("Image is too large. Maximum size is 20 MB.")

                mime_type = mimetypes.guess_type(str(image_path))[0]
                if mime_type not in (
                    "image/png", "image/jpeg", "image/webp",
                    "image/gif", "image/bmp"
                ):
                    raise ValueError(
                        "Unsupported image format. Use PNG, JPG, WEBP, GIF or BMP."
                    )

                encoded = base64.b64encode(image_bytes).decode("ascii")
                image_url = f"data:{mime_type};base64,{encoded}"

                user_message["content"] = [
                    {"type": "text", "text": question},
                    {"type": "image_url", "image_url": {"url": image_url}}
                ]
            except Exception as exc:
                self.chat_output.appendPlainText(
                    f"PRIM ERROR: Image upload failed: {exc}\\n"
                )
                return False

        request_messages.append(user_message)
        self.active_request = (question, image_path)
        self.messages.append({"role": "user", "content": question})
        self._save_session_messages()

        if not already_displayed:
            self.chat_output.appendPlainText(
                f"\nYOU: {question}"
                + (f" [Image: {image_path.name}]" if image_path else "")
                + "\n"
            )

        self.chat_input.setEnabled(True)
        self.image_button.setEnabled(True)
        self.stop_button.setText("■")
        self.stop_button.setToolTip("Stop PRIM response")
        self.stop_button.show()
        self.stop_button.setEnabled(True)

        self.worker = ChatWorker(request_messages, self.selected_model or None, self)
        self.worker.reply_ready.connect(self.chat_reply)
        self.worker.error.connect(self.chat_error)
        self.worker.cancelled.connect(self.chat_cancelled)
        self.worker.finished.connect(self.worker_finished)
        self.worker.finished.connect(self.worker.deleteLater)
        self.worker.start()
        return True

    def _start_next_queued(self):
        while self.message_queue:
            question, image_path = self.message_queue.pop(0)
            if self._start_chat_request(
                question, image_path, already_displayed=True
            ):
                return

        self.chat_input.setEnabled(True)
        self.image_button.setEnabled(True)
        if self.resume_request is not None:
            self.stop_button.setText("▶")
            self.stop_button.setToolTip(
                "Resume response (restarts the interrupted request)"
            )
            self.stop_button.show()
            self.stop_button.setEnabled(True)
        else:
            self.stop_button.hide()
        self.chat_input.setFocus()

    def worker_finished(self):
        self.worker = None
        self._start_next_queued()

    def chat_reply(self, answer):
        self.resume_request = None
        self.active_request = None
        self.messages.append({"role": "assistant", "content": answer})
        self._save_session_messages()
        self.append_colored_reply(answer)

    def chat_error(self, error):
        self.resume_request = None
        self.active_request = None
        if self.messages and self.messages[-1].get("role") == "user":
            self.messages.pop()
        self._save_session_messages()
        self.chat_output.appendPlainText(f"PRIM ERROR: {error}\\n")

    def stop_chat(self):
        if self.worker is not None and self.worker.isRunning():
            self.resume_request = self.active_request
            self.stop_button.setEnabled(False)
            self.worker.cancel()
            return

        if self.worker is None and self.resume_request is not None:
            question, image_path = self.resume_request
            self.resume_request = None
            self.chat_output.appendPlainText(
                "PRIM: Resuming the interrupted request...\\n"
            )
            if not self._start_chat_request(
                question, image_path, already_displayed=True
            ):
                self.resume_request = (question, image_path)
                self.stop_button.setText("▶")
                self.stop_button.setToolTip(
                    "Resume response (restarts the interrupted request)"
                )
                self.stop_button.show()
                self.stop_button.setEnabled(True)

    def chat_cancelled(self):
        if self.messages and self.messages[-1].get("role") == "user":
            self.messages.pop()
        self._save_session_messages()
        self.chat_output.appendPlainText("PRIM: Response stopped.\\n")

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.wait(185000)
        super().closeEvent(event)


app = QApplication(sys.argv)
window = PrimWindow()
window.start_saved_model()
window.show()
window.chat_input.setFocus()

app.aboutToQuit.connect(server.shutdown)
app.aboutToQuit.connect(server.server_close)

sys.exit(app.exec())

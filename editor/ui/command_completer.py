"""Popup suggestions for the Professional Command editor field.

Suggestions appear next to the existing QTextEdit while the user types, but
the field is only rewritten when the user chooses an item.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

from PySide6.QtCore import QEvent, QObject, QPoint, QTimer, Qt
from PySide6.QtGui import QKeyEvent, QTextCursor
from PySide6.QtWidgets import QListWidget, QListWidgetItem, QTextEdit

from editor.command_suggestions import (
    CommandSuggestion,
    apply_suggestion,
    list_path_command_names,
    suggestions_for,
)


class CommandSuggestionPopup(QListWidget):
    """Frameless list shown under the command field."""

    def __init__(self, editor: QTextEdit) -> None:
        parent = editor.window() if editor.window() is not None else editor
        super().__init__(parent)
        self.setObjectName("CommandSuggestionPopup")
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setUniformItemSizes(True)
        self.setMaximumHeight(180)
        self.hide()
        self._editor = editor

    def apply_theme(self, is_dark: bool) -> None:
        if is_dark:
            self.setStyleSheet(
                "QListWidget#CommandSuggestionPopup {"
                " background: #111827; color: #F8FAFC; border: 1px solid #475569;"
                " padding: 2px; outline: none; }"
                "QListWidget#CommandSuggestionPopup::item { padding: 4px 8px; }"
                "QListWidget#CommandSuggestionPopup::item:selected,"
                "QListWidget#CommandSuggestionPopup::item:hover {"
                " background: #334155; color: #FFFFFF; }"
            )
        else:
            self.setStyleSheet(
                "QListWidget#CommandSuggestionPopup {"
                " background: #FFFFFF; color: #111827; border: 1px solid #CBD5E1;"
                " padding: 2px; outline: none; }"
                "QListWidget#CommandSuggestionPopup::item { padding: 4px 8px; }"
                "QListWidget#CommandSuggestionPopup::item:selected,"
                "QListWidget#CommandSuggestionPopup::item:hover {"
                " background: #E2E8F0; color: #111827; }"
            )


class CommandFieldCompleter(QObject):
    """Attach explicit command and flag suggestions to a QTextEdit."""

    def __init__(
        self,
        editor: QTextEdit,
        *,
        extra_commands_provider: Callable[[], Sequence[str]] | None = None,
        path_names_provider: Callable[[], Sequence[str]] | None = None,
        enabled_provider: Callable[[], bool] | None = None,
        is_dark_provider: Callable[[], bool] | None = None,
        busy_provider: Callable[[], bool] | None = None,
    ) -> None:
        super().__init__(editor)
        self._editor = editor
        self._extra_commands_provider = extra_commands_provider or (lambda: ())
        self._path_names_provider = path_names_provider or list_path_command_names
        self._enabled_provider = enabled_provider or (lambda: True)
        self._is_dark_provider = is_dark_provider or (lambda: True)
        self._busy_provider = busy_provider or (lambda: False)
        self._popup = CommandSuggestionPopup(editor)
        self._suggestions: tuple[CommandSuggestion, ...] = ()
        self._updating = False
        self._popup.itemClicked.connect(self._on_item_clicked)
        editor.installEventFilter(self)
        editor.textChanged.connect(self.refresh)
        editor.cursorPositionChanged.connect(self.refresh)
        self.apply_theme()

    @property
    def popup(self) -> CommandSuggestionPopup:
        return self._popup

    @property
    def suggestions(self) -> tuple[CommandSuggestion, ...]:
        return self._suggestions

    def apply_theme(self) -> None:
        self._popup.apply_theme(self._is_dark_provider())

    def hide_popup(self) -> None:
        self._popup.hide()
        self._popup.clear()

    def refresh(self) -> None:
        if self._updating or self._busy_provider() or not self._enabled_provider():
            self._suggestions = ()
            self.hide_popup()
            return
        text = self._editor.toPlainText()
        cursor = self._editor.textCursor().position()
        extras = list(self._extra_commands_provider()) + list(self._path_names_provider())
        matches = suggestions_for(text, cursor, extra_commands=extras)
        self._suggestions = matches
        if not matches or not self._editor.hasFocus():
            self.hide_popup()
            return
        self._populate(matches)
        self._reposition()
        if not self._popup.isVisible():
            self._popup.show()

    def accept_current(self) -> bool:
        item = self._popup.currentItem()
        if item is None or not self._popup.isVisible():
            return False
        suggestion = item.data(Qt.ItemDataRole.UserRole)
        if not isinstance(suggestion, CommandSuggestion):
            return False
        self._apply(suggestion)
        return True

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        if watched is not self._editor:
            return False
        if event.type() == QEvent.Type.KeyPress and self._popup.isVisible():
            key_event = event
            if not isinstance(key_event, QKeyEvent):
                return False
            key = key_event.key()
            if key in (Qt.Key.Key_Down, Qt.Key.Key_Up):
                self._move_selection(-1 if key == Qt.Key.Key_Up else 1)
                return True
            if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Tab):
                return self.accept_current()
            if key == Qt.Key.Key_Escape:
                self.hide_popup()
                return True
        if event.type() == QEvent.Type.FocusOut:
            QTimer.singleShot(0, self._hide_if_inactive)
        if event.type() == QEvent.Type.Hide:
            self.hide_popup()
        return False

    def _populate(self, matches: tuple[CommandSuggestion, ...]) -> None:
        current = self._popup.currentRow()
        self._popup.clear()
        for suggestion in matches:
            item = QListWidgetItem(suggestion.label or suggestion.text)
            item.setData(Qt.ItemDataRole.UserRole, suggestion)
            self._popup.addItem(item)
        row = current if 0 <= current < self._popup.count() else 0
        if self._popup.count():
            self._popup.setCurrentRow(row)

    def _reposition(self) -> None:
        width = max(180, self._editor.width())
        row_height = self._popup.sizeHintForRow(0) if self._popup.count() else 24
        height = min(self._popup.maximumHeight(), max(row_height, row_height * self._popup.count() + 8))
        self._popup.resize(width, height)
        parent = self._popup.parentWidget() or self._editor
        origin = self._editor.mapTo(parent, QPoint(0, self._editor.height()))
        self._popup.move(origin)
        self._popup.raise_()

    def _move_selection(self, delta: int) -> None:
        if self._popup.count() == 0:
            return
        row = max(0, min(self._popup.count() - 1, self._popup.currentRow() + delta))
        self._popup.setCurrentRow(row)

    def _on_item_clicked(self, item: QListWidgetItem) -> None:
        suggestion = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(suggestion, CommandSuggestion):
            self._apply(suggestion)

    def _apply(self, suggestion: CommandSuggestion) -> None:
        self._updating = True
        try:
            current = self._editor.toPlainText()
            updated = apply_suggestion(current, suggestion)
            prefix = current[: suggestion.start]
            suffix = current[suggestion.end :]
            replacement_end = len(updated) - len(suffix) if suffix else len(updated)
            replacement = updated[len(prefix): replacement_end]
            cursor = self._editor.textCursor()
            cursor.beginEditBlock()
            cursor.setPosition(suggestion.start)
            cursor.setPosition(suggestion.end, QTextCursor.MoveMode.KeepAnchor)
            cursor.insertText(replacement)
            cursor.endEditBlock()
            self._editor.setTextCursor(cursor)
        finally:
            self._updating = False
            self.hide_popup()

    def _hide_if_inactive(self) -> None:
        if not self._editor.hasFocus():
            self.hide_popup()

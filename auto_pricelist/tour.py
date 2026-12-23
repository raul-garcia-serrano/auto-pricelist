"""Guided tour: dims the window, highlights one control at a time and explains it in a bubble."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from PySide6.QtCore import QEvent, QPoint, QRect, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                               QWidget)

from auto_pricelist import theme
from auto_pricelist.i18n import tr


@dataclass
class TourStep:
    key: str                                    # texts: tour_<key>_title / tour_<key>_text
    targets: Callable[[], list[QWidget]]        # widgets to highlight; none = centred welcome bubble
    before: Callable[[], None] | None = None    # e.g. switch tab or scroll the control into view


class Tour(QWidget):
    PAD = 6
    GAP = 18

    def __init__(self, window: QWidget, steps: list[TourStep], lang: Callable[[], str],
                 on_close: Callable[[], None]):
        super().__init__(window)
        self.window_, self.steps, self.lang, self.on_close = window, steps, lang, on_close
        self.index = 0
        self.hole = QRect()
        self.setFocusPolicy(Qt.StrongFocus)

        self.bubble = QFrame(self, objectName="TourBubble")
        self.bubble.setFixedWidth(380)
        shadow = QGraphicsDropShadowEffect(self.bubble, blurRadius=28, offset=QPoint(0, 6))
        shadow.setColor(QColor(0, 0, 0, 110))
        self.bubble.setGraphicsEffect(shadow)
        lay = QVBoxLayout(self.bubble)
        lay.setContentsMargins(22, 18, 22, 16)
        lay.setSpacing(8)
        self.counter = QLabel(objectName="TourCounter")
        self.title = QLabel(objectName="TourTitle", wordWrap=True)
        self.text = QLabel(objectName="TourText", wordWrap=True, textFormat=Qt.RichText)
        for label in (self.title, self.text):
            label.setFixedWidth(380 - 44)  # fixed width so wrapped text gets its full height
        self.dots = QLabel(objectName="TourDots")
        top = QHBoxLayout()
        top.addWidget(self.counter)
        top.addStretch()
        top.addWidget(self.dots)
        lay.addLayout(top)
        lay.addWidget(self.title)
        lay.addWidget(self.text)
        lay.addSpacing(6)
        row = QHBoxLayout()
        self.skip_btn = QPushButton(objectName="TourSkip")
        self.prev_btn = QPushButton()
        self.next_btn = QPushButton(objectName="TourNext")
        for b in (self.skip_btn, self.prev_btn, self.next_btn):
            b.setFocusPolicy(Qt.NoFocus)  # keep keyboard navigation on the overlay
            b.setCursor(Qt.PointingHandCursor)
        self.skip_btn.clicked.connect(self.finish)
        self.prev_btn.clicked.connect(self.prev)
        self.next_btn.clicked.connect(self.next)
        row.addWidget(self.skip_btn)
        row.addStretch()
        row.addWidget(self.prev_btn)
        row.addWidget(self.next_btn)
        lay.addLayout(row)

        window.installEventFilter(self)
        self.hide()

    # ---------- public ----------
    def start(self) -> None:
        self.index = 0
        self.setGeometry(self.window_.rect())
        self.show()
        self.raise_()
        self.setFocus()
        self._show_step()

    def refresh(self) -> None:
        """Re-render the current step (e.g. after a language change)."""
        if self.isVisible():
            self._show_step()

    def next(self) -> None:
        if self.index >= len(self.steps) - 1:
            self.finish()
        else:
            self.index += 1
            self._show_step()

    def prev(self) -> None:
        if self.index > 0:
            self.index -= 1
            self._show_step()

    def finish(self) -> None:
        self.hide()
        self.on_close()

    # ---------- rendering ----------
    def _show_step(self) -> None:
        step = self.steps[self.index]
        if step.before:
            step.before()
        lang, n, last = self.lang(), len(self.steps), self.index == len(self.steps) - 1
        self.counter.setText(tr(lang, "tour_counter", i=self.index + 1, n=n).upper())
        self.title.setText(tr(lang, f"tour_{step.key}_title"))
        self.text.setText(tr(lang, f"tour_{step.key}_text"))
        self.dots.setText("".join("●" if i == self.index else "○" for i in range(n)))
        self.skip_btn.setText(tr(lang, "tour_skip"))
        self.skip_btn.setVisible(not last)
        self.prev_btn.setText(tr(lang, "tour_prev"))
        self.prev_btn.setVisible(self.index > 0)
        self.next_btn.setText(tr(lang, "tour_start" if self.index == 0 else ("tour_finish" if last else "tour_next")))
        QTimer.singleShot(0, self._place)  # after tab switches / scrolling have been laid out

    def _place(self) -> None:
        if not self.isVisible():
            return
        targets = [w for w in self.steps[self.index].targets() if w.isVisible()]
        self.hole = QRect()
        for w in targets:
            self.hole = self.hole.united(QRect(w.mapTo(self.window_, QPoint(0, 0)), w.size()))
        if not self.hole.isNull():
            self.hole = self.hole.adjusted(-self.PAD, -self.PAD, self.PAD, self.PAD).intersected(self.rect())

        self.bubble.adjustSize()
        b, r, h, g = self.bubble.size(), self.rect().adjusted(12, 12, -12, -12), self.hole, self.GAP
        if h.isNull():
            pos = QPoint(r.center().x() - b.width() // 2, r.center().y() - b.height() // 2)
        else:
            # right, left, below, above the highlighted area; slid along the free axis to stay on screen
            side = [QPoint(h.right() + g, h.top()), QPoint(h.left() - g - b.width(), h.top())]
            vert = [QPoint(h.left(), h.bottom() + g), QPoint(h.left(), h.top() - g - b.height())]
            options = ([QPoint(p.x(), max(r.top(), min(p.y(), r.bottom() - b.height()))) for p in side]
                       + [QPoint(max(r.left(), min(p.x(), r.right() - b.width())), p.y()) for p in vert])
            pos = next((p for p in options if r.contains(QRect(p, b))),
                       QPoint(r.center().x() - b.width() // 2, r.bottom() - b.height()))
        self.bubble.move(pos)
        self.update()

    def paintEvent(self, event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        shade = QPainterPath()
        shade.addRect(QRectF(self.rect()))
        if not self.hole.isNull():
            hole = QPainterPath()
            hole.addRoundedRect(QRectF(self.hole), 8, 8)
            shade = shade.subtracted(hole)
        p.fillPath(shade, QColor(0, 0, 0, 150))
        if not self.hole.isNull():
            p.setPen(QPen(QColor(theme.ORANGE), 2))
            p.drawRoundedRect(QRectF(self.hole), 8, 8)

    # ---------- input ----------
    def eventFilter(self, obj, event) -> bool:
        if obj is self.window_ and event.type() == QEvent.Resize and self.isVisible():
            self.setGeometry(self.window_.rect())
            self._place()
        return False

    def mousePressEvent(self, event) -> None:
        event.accept()  # the app is not usable while the tour is shown

    def keyPressEvent(self, event) -> None:
        key = event.key()
        if key == Qt.Key_Escape:
            self.finish()
        elif key in (Qt.Key_Right, Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space, Qt.Key_PageDown):
            self.next()
        elif key in (Qt.Key_Left, Qt.Key_Backspace, Qt.Key_PageUp):
            self.prev()
        else:
            super().keyPressEvent(event)

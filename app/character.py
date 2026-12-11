"""Character rendering for Claude Buddy - 8-bit Chef character.

Original pixel-art design (not any licensed character):
- Red chef hat with white band
- Blue overalls, black moustache
- Cooking station: stove with pot and frying pan
- Working: chef stirs/flips food, steam rises
- Idle: chef rests, breathing, occasional look-around
"""
from enum import Enum
from typing import Optional
from PySide6.QtCore import Qt, QPoint, QRect, QTimer
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont, QPolygon
from PySide6.QtWidgets import QWidget

from .animation import AnimationController, AnimationState


class CharacterWidget(QWidget):
    """Widget that renders the 8-bit chef character."""

    # 8-bit chef palette (original design)
    COLORS = {
        "red_hat": QColor(200, 60, 60),        # Chef hat red
        "red_hat_dark": QColor(150, 45, 45),
        "white": QColor(255, 255, 255),
        "overall_blue": QColor(70, 110, 190),  # Overalls blue
        "overall_dark": QColor(50, 85, 150),
        "skin": QColor(240, 190, 150),
        "black": QColor(25, 25, 25),
        "stove_gray": QColor(110, 110, 120),
        "stove_dark": QColor(80, 80, 90),
        "pot_blue": QColor(60, 120, 200),
        "pan_yellow": QColor(230, 200, 60),
        "spatula": QColor(160, 120, 60),
        "steam": QColor(180, 180, 200),
        "eye_dark": QColor(40, 40, 40),
        "mouth": QColor(60, 40, 30),
    }

    def __init__(self, controller: AnimationController, settings, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.settings = settings
        self._size = settings.character_size
        self._scale = 1.0
        self._speech_text: Optional[str] = None
        self._speech_timer: int = 0
        self._speech_duration: int = 2000  # ms

        # Connect to animation events
        controller.on("frame_changed", self._on_frame_changed)
        controller.on("state_changed", self._on_state_changed)

        # Update timer for speech bubble
        self._speech_update_timer = QTimer(self)
        self._speech_update_timer.setInterval(50)
        self._speech_update_timer.timeout.connect(self._update_speech)

        self.setFixedSize(self._size, self._size)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setAttribute(Qt.WA_OpaquePaintEvent, False)

    def set_size(self, size: int) -> None:
        """Update character size."""
        self._size = max(32, min(256, size))
        self.setFixedSize(self._size, self._size)
        self._scale = self._size / 96.0  # Base scale from 96px

    def show_speech(self, text: str, duration: int = 2000) -> None:
        """Show a speech bubble with text."""
        self._speech_text = text
        self._speech_timer = 0
        self._speech_duration = duration
        self.update()

    def _update_speech(self) -> None:
        if self._speech_text:
            self._speech_timer += 50
            if self._speech_timer >= self._speech_duration:
                self._speech_text = None
                self.update()

    def _on_frame_changed(self, frame_index: int) -> None:
        self.update()

    def _on_state_changed(self, old_state, new_state) -> None:
        self.update()

    def paintEvent(self, event) -> None:
        """Paint the 8-bit chef character."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, False)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, False)
        painter.setRenderHint(QPainter.TextAntialiasing, False)

        # Enable nearest-neighbor scaling for pixel art
        painter.scale(self._scale, self._scale)
        base_size = 96
        center = base_size // 2

        state = self.controller.get_state()
        frame = self.controller.get_current_frame()

        # Calculate vertical bob for idle/working breathing
        bob = self._get_bob_offset(state, frame)

        # Draw shadow
        self._draw_shadow(painter, center, bob)

        # Draw stove and cooking station (static background)
        self._draw_stove(painter, frame, state)

        # Draw chef body, hat, face
        self._draw_chef(painter, center, bob, frame, state)

        # State-specific elements
        if state == AnimationState.WORKING:
            self._draw_working(painter, center, bob, frame)
        elif state == AnimationState.THINKING:
            self._draw_thinking(painter, center, bob, frame)
        elif state == AnimationState.WAITING:
            self._draw_waiting(painter, center, bob, frame)
        elif state == AnimationState.COMPLETED:
            self._draw_completed(painter, center, bob, frame)
        elif state == AnimationState.SLEEPING:
            self._draw_zzz(painter, center, bob, frame)

        # Draw sparkle effect
        if self.controller.is_sparkling():
            self._draw_sparkle(painter, center, bob)

        # Draw speech bubble
        if self._speech_text:
            self._draw_speech_bubble(painter, center, bob)

        painter.end()

    # ------------------------------------------------------------------
    # Frame-offset semantics (per animation frame_index)
    # idle:     [0,1,2,3,4,5,6,7]
    # working:  [0,1,2,3,2,1,4,5]  (3 = flip)
    # thinking: [0,6,7,6,0,8]
    # waiting:  [0,9,0,9,10,10,0,9]
    # completed:[0,1,2,3,4,5,6,7,8,9]
    # sleeping: [0,1,2,3,4,5]

    def _get_bob_offset(self, state: AnimationState, frame: int) -> int:
        """Return subtle vertical bob for the frame."""
        if state in (AnimationState.IDLE, AnimationState.WORKING):
            if frame in (1, 2, 4, 5):
                return 1 if frame in (1, 4) else -1
            if frame in (3, 6, 7):
                return 0
            return 0
        return 0

    # ------------------------------------------------------------------
    # Primitive drawing helpers (base coordinates, 96x96 space)
    def _px_rect(self, painter: QPainter, x: int, y: int, w: int, h: int, color) -> None:
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(color))
        painter.drawRect(x, y, w, h)

    def _px_ellipse(self, painter: QPainter, x: int, y: int, w: int, h: int, color) -> None:
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(color))
        painter.drawEllipse(x, y, w, h)

    def _px_poly(self, painter: QPainter, points, color) -> None:
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(color))
        painter.drawPolygon(QPolygon([QPoint(int(px), int(py)) for px, py in points]))

    # ------------------------------------------------------------------
    def _draw_shadow(self, painter: QPainter, center: int, bob: int) -> None:
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(0, 0, 0, 100)))
        # Simple shadow under stove area
        painter.drawEllipse(center - 25, 92 + bob, 50, 6)

    # ------------------------------------------------------------------
    def _draw_stove(self, painter: QPainter, frame: int, state: AnimationState) -> None:
        """Draw the stove and cooking station."""
        # Stove body
        self._px_rect(painter, 14, 62, 68, 34, self.COLORS["stove_gray"])
        # Stove top panel
        self._px_rect(painter, 14, 60, 68, 4, self.COLORS["stove_dark"])
        # Burners
        self._px_rect(painter, 22, 58, 8, 2, self.COLORS["stove_dark"])
        self._px_rect(painter, 66, 58, 8, 2, self.COLORS["stove_dark"])
        # Pot (left)
        self._px_ellipse(painter, 24, 48, 16, 12, self.COLORS["pot_blue"])
        # Pot lid
        self._px_rect(painter, 28, 42, 8, 4, self.COLORS["overall_dark"])
        # Frying pan (right)
        self._px_ellipse(painter, 56, 48, 16, 12, self.COLORS["pan_yellow"])
        # Pan handle
        self._px_rect(painter, 68, 46, 6, 2, self.COLORS["spatula"])
        # Spatula resting on pan edge (moves during working)
        if state == AnimationState.WORKING:
            # Stirring: spatula slides along the pan rim
            sx = 58 + (frame % 4) * 2
            self._px_rect(painter, sx, 46, 4, 2, self.COLORS["spatula"])

    # ------------------------------------------------------------------
    def _draw_chef(self, painter: QPainter, center: int, bob: int, frame: int,
                    state: AnimationState) -> None:
        """Draw chef hat, head, face, overalls."""
        # Hat (red chef hat with white band) - classic triangle with brim
        hat_x0, hat_y0 = center - 12, -6 + bob
        self._px_poly(painter, [
            (center - 12, hat_y0 + 30),
            (center - 24, hat_y0 + 2),
            (center - 6, hat_y0 + 12),
            (center + 6, hat_y0 + 12),
            (center + 24, hat_y0 + 2),
            (center + 12, hat_y0 + 30),
        ], self.COLORS["red_hat"])
        # White band on hat
        self._px_rect(painter, center - 6, hat_y0 + 8, 12, 6, self.COLORS["white"])
        # Hat brim
        self._px_rect(painter, center - 24, hat_y0 + 30, 48, 4, self.COLORS["red_hat_dark"])

        # Head (skin) - slightly bobbed
        head_x = center - 8
        head_y = center - 4 + bob
        self._px_ellipse(painter, head_x, head_y, 16, 12, self.COLORS["skin"])
        # Eyes
        blink = (frame == 5) or (state == AnimationState.SLEEPING)
        # Left eye
        if blink:
            # Closed eyes: arcs (simple horizontal lines)
            painter.setPen(QPen(self.COLORS["eye_dark"], 1))
            painter.drawLine(center - 8, head_y + 4, center - 4, head_y + 4)
            painter.drawLine(center + 4, head_y + 4, center + 8, head_y + 4)
        else:
            self._px_rect(painter, center - 8, head_y + 1, 4, 4, self.COLORS["eye_dark"])
            self._px_rect(painter, center + 4, head_y + 1, 4, 4, self.COLORS["eye_dark"])
        # Right eye
        if blink:
            painter.drawLine(center + 4, head_y + 4, center + 8, head_y + 4)
            painter.drawLine(center - 4, head_y + 4, center - 8, head_y + 4)
        else:
            self._px_rect(painter, center - 4, head_y + 1, 4, 4, self.COLORS["eye_dark"])
            self._px_rect(painter, center + 8, head_y + 1, 4, 4, self.COLORS["eye_dark"])

        # Moustache (black) - between the eyes
        self._px_rect(painter, center - 2, head_y + 6, 4, 2, self.COLORS["black"])
        # Mouth
        painter.setPen(QPen(self.COLORS["mouth"], 1))
        painter.drawLine(center - 2, head_y + 9, center + 2, head_y + 9)

        # Overalls (blue)
        self._px_rect(painter, center - 10, head_y + 12, 20, 14, self.COLORS["overall_blue"])
        # Overalls straps
        self._px_rect(painter, center - 10, head_y + 12, 4, 14, self.COLORS["overall_dark"])
        self._px_rect(painter, center + 6, head_y + 12, 4, 14, self.COLORS["overall_dark"])
        # Gloves at sides
        self._px_ellipse(painter, center - 14, head_y + 16, 6, 6, self.COLORS["white"])
        self._px_ellipse(painter, center + 18, head_y + 16, 6, 6, self.COLORS["white"])

        # Face expression tweaks based on frame
        if frame in (3, 4):  # look left / look right
            pass  # eyes remain; could shift head
        if frame in (6, 7) and state == AnimationState.IDLE:
            pass

    # ------------------------------------------------------------------
    def _draw_working(self, painter: QPainter, center: int, bob: int, frame: int) -> None:
        """Working animation: stir/flip food at stove, steam rises."""
        # Chef holds spatula while stirring (frame 1,2,4,5 pattern handled by frame)
        # Steam particles above pot when actively cooking
        if frame in (1, 2, 4, 5):
            for i in range(3):
                sx = center - 20 + (frame + i) * 3
                sy = 40 - (frame % 3) * 2 - i * 2
                self._px_ellipse(painter, sx, sy, 2, 2, self.COLORS["steam"])
        # When frame index == 3 (flip), pan is flipped - tilt pan handle
        # Flip effect: draw pan handle angled up slightly
        if frame == 3:
            painter.setPen(QPen(self.COLORS["spatula"], 1))
            painter.drawLine(center + 20, 44, center + 26, 38)

    # ------------------------------------------------------------------
    def _draw_thinking(self, painter: QPainter, center: int, bob: int, frame: int) -> None:
        """Thinking animation: thought bubble with pulsing dots."""
        # Thought bubble to the right of chef
        bubble_x = center + 20
        bubble_y = center - 20 + bob
        self._px_rect(painter, bubble_x, bubble_y, 24, 16, QColor(255, 255, 255))
        painter.setPen(QPen(self.COLORS["black"], 1))
        painter.drawRect(bubble_x, bubble_y, 24, 16)
        # Tail
        self._px_rect(painter, bubble_x + 4, bubble_y + 16, 8, 2, QColor(255, 255, 255))
        painter.setPen(QPen(self.COLORS["black"], 1))
        painter.drawRect(bubble_x + 4, bubble_y + 16, 8, 2)
        # Pulsing dots
        for i in range(3):
            dot_x = bubble_x + 4 + i * 6
            if frame in (7, 8):
                self._px_rect(painter, dot_x, bubble_y + 6 + (frame % 2) * 2, 3, 3,
                              self.COLORS["black"])

    # ------------------------------------------------------------------
    def _draw_waiting(self, painter: QPainter, center: int, bob: int, frame: int) -> None:
        """Waiting animation: chef checks watch and taps foot."""
        # Watch on chef's wrist (left side)
        watch_x = center - 22
        watch_y = center - 12 + bob
        self._px_ellipse(painter, watch_x, watch_y, 8, 8, self.COLORS["pot_blue"])
        # Foot tap animation (frame 10)
        if frame == 10:
            self._px_ellipse(painter, center + 14, center + 30 + bob, 8, 4, self.COLORS["overall_blue"])

    # ------------------------------------------------------------------
    def _draw_completed(self, painter: QPainter, center: int, bob: int, frame: int) -> None:
        """Completed animation: chef presents dish, happy bounce."""
        # Happy bounce via bob for frames 1-5
        if frame in (1, 2, 3, 4, 5):
            bob = bob + (frame % 2)
        # Chef's hands up in a "present" pose (simple: two white pixels raised)
        self._px_rect(painter, center - 10, center - 8 + bob, 4, 6, self.COLORS["white"])
        self._px_rect(painter, center + 6, center - 8 + bob, 4, 6, self.COLORS["white"])

    # ------------------------------------------------------------------
    def _draw_zzz(self, painter: QPainter, center: int, bob: int, frame: int) -> None:
        """Draw floating Zzz particles for sleeping."""
        for i in range(3):
            painter.setPen(QPen(self.COLORS["steam"], 1))
            painter.drawText(center + 20 + i * 4, center - 40 - i * 8, "Z")

    # ------------------------------------------------------------------
    def _draw_sparkle(self, painter: QPainter, center: int, bob: int) -> None:
        """Draw sparkle effect near character."""
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(self.COLORS["white"]))
        for i in range(4):
            x = center - 15 + (i % 2) * 30
            y = center - 20 - (i // 2) * 15 + bob
            size = 3 if (i % 2 == 0) else 2
            painter.drawEllipse(x, y, size, size)

    # ------------------------------------------------------------------
    def _draw_speech_bubble(self, painter: QPainter, center: int, bob: int) -> None:
        """Draw speech bubble above character."""
        if not self._speech_text:
            return

        painter.setFont(QFont("Segoe UI", 9))
        metrics = painter.fontMetrics()
        text_width = metrics.horizontalAdvance(self._speech_text)
        text_height = metrics.height()

        padding = 8
        bubble_width = text_width + padding * 2
        bubble_height = text_height + padding * 2

        bubble_x = center - bubble_width // 2
        bubble_y = center - 70 + bob - bubble_height

        # Bubble background
        painter.setPen(QPen(self.COLORS["black"], 1))
        painter.setBrush(QBrush(QColor(255, 255, 255)))
        painter.drawRoundedRect(bubble_x, bubble_y, bubble_width, bubble_height, 6, 6)

        # Bubble tail
        tail_points = QPolygon([
            QPoint(center, bubble_y + bubble_height),
            QPoint(center - 6, bubble_y + bubble_height + 8),
            QPoint(center + 6, bubble_y + bubble_height + 8),
        ])
        painter.drawPolygon(tail_points)

        # Text
        painter.setPen(QPen(self.COLORS["black"]))
        painter.drawText(
            bubble_x + padding, bubble_y + padding + text_height - 2,
            self._speech_text
        )

from PyQt6.QtWidgets import (
    QWidget, QPushButton, QLabel, QFrame, QVBoxLayout, QHBoxLayout,
    QGraphicsDropShadowEffect, QProgressBar
)
from PyQt6.QtCore import (
    Qt, QPropertyAnimation, QEasingCurve, pyqtProperty, QRect, 
    QPoint, QSize, QTimer, pyqtSignal
)
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QLinearGradient, QPainterPath, QFont
import math

class ModernCard(QFrame):
    """Modern card widget with sleek dark theme styling"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ModernCard")
        self.setFrameShape(QFrame.Shape.StyledPanel)
        
        # Subtle shadow
        self.shadow = QGraphicsDropShadowEffect(self)
        self.shadow.setBlurRadius(20)
        self.shadow.setXOffset(0)
        self.shadow.setYOffset(4)
        self.shadow.setColor(QColor(0, 0, 0, 40))
        self.setGraphicsEffect(self.shadow)
        
        self.setStyleSheet("""
            ModernCard {
                background-color: #151e2d;
                border-radius: 14px;
                border: 1px solid #1e293b;
            }
            ModernCard:hover {
                border: 1px solid #253248;
            }
        """)

class GlassCard(QWidget):
    """Enhanced card widget with Intel dark theme"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAutoFillBackground(False)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Add subtle shadow
        self.shadow = QGraphicsDropShadowEffect(self)
        self.shadow.setBlurRadius(12)
        self.shadow.setXOffset(0)
        self.shadow.setYOffset(2)
        self.shadow.setColor(QColor(0, 0, 0, 50))
        self.setGraphicsEffect(self.shadow)
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Create rounded rectangle path
        path = QPainterPath()
        path.addRoundedRect(0, 0, self.width(), self.height(), 12, 12)
        
        # Intel dark theme background
        painter.fillPath(path, QColor(21, 28, 40, 240))  # #151e2d
        
        # Border - subtle cyan on hover, otherwise dark
        pen = QPen(QColor(30, 42, 58, 200), 1)  # #1e293b
        painter.setPen(pen)
        painter.drawPath(path)

class AnimatedButton(QPushButton):
    """Sleek button with smooth color transitions, ripple effect, and modern styling"""
    
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setMinimumHeight(38)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._color = QColor("#00b4d8")
        self._hover_color = QColor("#48cae4")
        self._current_color = self._color
        self._style_applied = False
        self._scale = 1.0
        self._ripple_pos = QPoint(0, 0)
        self._ripple_radius = 0
        self._ripple_opacity = 0
        
        # Color animation
        self.color_animation = QPropertyAnimation(self, b"buttonColor")
        self.color_animation.setDuration(150)
        self.color_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        
        # Scale animation
        self.scale_animation = QPropertyAnimation(self, b"buttonScale")
        self.scale_animation.setDuration(100)
        self.scale_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        
        # Ripple animation
        self.ripple_animation = QPropertyAnimation(self, b"rippleRadius")
        self.ripple_animation.setDuration(400)
        self.ripple_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        
        self.ripple_fade = QPropertyAnimation(self, b"rippleOpacity")
        self.ripple_fade.setDuration(300)
        self.ripple_fade.setEasingCurve(QEasingCurve.Type.InCubic)
    
    def showEvent(self, event):
        if not self._style_applied:
            self._current_color = self._color
            self._apply_style()
            self._style_applied = True
        super().showEvent(event)
    
    def _apply_style(self):
        """Sleek outlined button with accent fill"""
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: rgba({self._current_color.red()}, {self._current_color.green()}, {self._current_color.blue()}, 0.12);
                color: {self._current_color.name()};
                border: 1px solid rgba({self._current_color.red()}, {self._current_color.green()}, {self._current_color.blue()}, 0.35);
                border-radius: 8px;
                font-weight: 600;
                font-family: 'Segoe UI';
                font-size: 10px;
                padding: 8px 18px;
            }}
            QPushButton:hover {{
                background-color: rgba({self._current_color.red()}, {self._current_color.green()}, {self._current_color.blue()}, 0.22);
                border: 1px solid {self._current_color.name()};
            }}
            QPushButton:pressed {{
                background-color: rgba({self._current_color.red()}, {self._current_color.green()}, {self._current_color.blue()}, 0.32);
            }}
            QPushButton:disabled {{
                background-color: rgba(30, 41, 59, 0.5);
                color: #64748b;
                border: 1px solid #1e293b;
            }}
        """)
    
    def paintEvent(self, event):
        """Custom paint for ripple effect"""
        super().paintEvent(event)
        
        if self._ripple_opacity > 0 and self._ripple_radius > 0:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            ripple_color = QColor(255, 255, 255, int(self._ripple_opacity * 80))
            painter.setBrush(ripple_color)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(self._ripple_pos, int(self._ripple_radius), int(self._ripple_radius))
    
    def mousePressEvent(self, event):
        """Handle press with ripple and scale"""
        self._ripple_pos = event.pos()
        
        # Start ripple
        max_radius = max(self.width(), self.height())
        self.ripple_animation.stop()
        self.ripple_animation.setStartValue(0)
        self.ripple_animation.setEndValue(max_radius)
        self._ripple_opacity = 1.0
        self.ripple_animation.start()
        
        # Start scale down
        self.scale_animation.stop()
        self.scale_animation.setStartValue(1.0)
        self.scale_animation.setEndValue(0.97)
        self.scale_animation.start()
        
        super().mousePressEvent(event)
    
    def mouseReleaseEvent(self, event):
        """Handle release with scale up and ripple fade"""
        # Scale back up
        self.scale_animation.stop()
        self.scale_animation.setStartValue(self._scale)
        self.scale_animation.setEndValue(1.0)
        self.scale_animation.start()
        
        # Fade ripple
        self.ripple_fade.stop()
        self.ripple_fade.setStartValue(self._ripple_opacity)
        self.ripple_fade.setEndValue(0.0)
        self.ripple_fade.start()
        
        super().mouseReleaseEvent(event)
    
    def enterEvent(self, event):
        """Mouse enter with color transition"""
        self.color_animation.stop()
        self.color_animation.setStartValue(self._current_color)
        self.color_animation.setEndValue(self._hover_color)
        self.color_animation.start()
        super().enterEvent(event)
    
    def leaveEvent(self, event):
        """Mouse leave with color transition"""
        self.color_animation.stop()
        self.color_animation.setStartValue(self._current_color)
        self.color_animation.setEndValue(self._color)
        self.color_animation.start()
        super().leaveEvent(event)
    
    @pyqtProperty(QColor)
    def buttonColor(self):
        return self._current_color
    
    @buttonColor.setter
    def buttonColor(self, color):
        self._current_color = color
        self._apply_style()
    
    @pyqtProperty(float)
    def buttonScale(self):
        return self._scale
    
    @buttonScale.setter
    def buttonScale(self, scale):
        self._scale = scale
        # Note: For actual scaling, you'd need a custom paint or transform
        self.update()
    
    @pyqtProperty(float)
    def rippleRadius(self):
        return self._ripple_radius
    
    @rippleRadius.setter
    def rippleRadius(self, radius):
        self._ripple_radius = radius
        self.update()
    
    @pyqtProperty(float)
    def rippleOpacity(self):
        return self._ripple_opacity
    
    @rippleOpacity.setter
    def rippleOpacity(self, opacity):
        self._ripple_opacity = opacity
        self.update()

class CircularProgress(QWidget):
    """Circular progress bar with Intel dark theme design"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.value = 0
        self.max_value = 100
        self.width_ratio = 0.15
        self.color = QColor("#00b4d8")  # Intel cyan
        self.bg_color = QColor("#1e293b")  # Dark background track
        self.text_color = QColor("#ffffff")  # White text
        self.setMinimumSize(150, 150)
        
        # Initialize animated value BEFORE creating animation that uses it
        self._animated_value = 0
        
        # Animation
        self.animation = QPropertyAnimation(self, b"animatedValue")
        self.animation.setDuration(1000)
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
    
    def setValue(self, value):
        """Set progress value with animation"""
        self.animation.stop()
        self.animation.setStartValue(self._animated_value)
        self.animation.setEndValue(value)
        self.animation.start()
        self.value = value
    
    @pyqtProperty(float)
    def animatedValue(self):
        return self._animated_value
    
    @animatedValue.setter
    def animatedValue(self, value):
        self._animated_value = value
        self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Calculate dimensions
        side = min(self.width(), self.height())
        painter.setViewport((self.width() - side) // 2, (self.height() - side) // 2, side, side)
        painter.setWindow(0, 0, 200, 200)
        
        # Calculate progress
        progress = self._animated_value / self.max_value
        angle = int(progress * 360 * 16)
        
        # Draw background circle
        pen = QPen(self.bg_color, int(side * self.width_ratio))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawArc(20, 20, 160, 160, 0, 360 * 16)
        
        # Draw progress arc
        gradient = QLinearGradient(0, 0, 200, 200)
        gradient.setColorAt(0, self.color)
        gradient.setColorAt(1, self.color.lighter(120))
        
        pen = QPen(QBrush(gradient), int(side * self.width_ratio))
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawArc(20, 20, 160, 160, 90 * 16, -angle)
        
        # Draw text
        painter.setPen(self.text_color)
        font = QFont("Arial", 24, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(0, 0, 200, 200, Qt.AlignmentFlag.AlignCenter, f"{int(self._animated_value)}%")

class StatCard(ModernCard):
    """Statistic card widget with Intel dark theme styling"""
    
    def __init__(self, icon="📊", title="", value="--", unit="", parent=None):
        super().__init__(parent)
        
        # Main horizontal layout: Icon | Content
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(14, 12, 14, 12)
        main_layout.setSpacing(14)
        
        # Left: Icon container (Intel dark style)
        icon_container = QFrame()
        icon_container.setFixedSize(56, 56)
        icon_container.setStyleSheet("""
            QFrame {
                background-color: rgba(0, 200, 255, 0.1);
                border-radius: 12px;
                border: 1px solid rgba(0, 200, 255, 0.2);
            }
        """)
        icon_layout = QVBoxLayout(icon_container)
        icon_layout.setContentsMargins(0, 0, 0, 0)
        
        self.icon_label = QLabel(icon)
        self.icon_label.setFont(QFont("Segoe UI Emoji", 24))
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_layout.addWidget(self.icon_label)
        
        main_layout.addWidget(icon_container)
        
        # Right: Content area
        content_layout = QVBoxLayout()
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(2)
        
        # Title at top - subtle color
        self.title_label = QLabel(title)
        self.title_label.setFont(QFont("Segoe UI", 10))
        self.title_label.setStyleSheet("color: #94a3b8; background: transparent;")
        content_layout.addWidget(self.title_label)
        
        # Value + Unit combined in single label
        self._value = value
        self._unit = unit
        self.value_label = QLabel()
        self.value_label.setTextFormat(Qt.TextFormat.RichText)
        self._update_value_display()
        content_layout.addWidget(self.value_label)
        
        main_layout.addLayout(content_layout, 1)
        
        self.setLayout(main_layout)
        self.setMinimumHeight(80)
        self.setStyleSheet("""
            StatCard {
                background-color: #151e2d;
                border-radius: 12px;
                border: 1px solid #1e293b;
            }
            StatCard:hover {
                border: 1px solid #00b4d8;
            }
        """)
    
    def _update_value_display(self):
        """Update combined value+unit display with Intel cyan accent"""
        html = f'<span style="font-size:18pt; font-weight:bold; color:#00b4d8;">{self._value}</span>'
        if self._unit:
            html += f'<span style="font-size:12pt; font-weight:400; color:#66d9ff;"> {self._unit}</span>'
        self.value_label.setText(html)
    
    def setValue(self, value, unit=""):
        """Update the value"""
        self._value = str(value)
        if unit:
            self._unit = unit
        self._update_value_display()
    
    def setIcon(self, icon):
        """Update the icon"""
        self.icon_label.setText(icon)

class ModernProgressBar(QProgressBar):
    """Modern styled progress bar with Intel dark theme"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTextVisible(True)
        self.setFixedHeight(18)
        self._color = "#00b4d8"  # Intel cyan
        self._apply_style()
        
    def _apply_style(self):
        """Apply Intel dark theme style"""
        lighter_color = QColor(self._color).lighter(115).name()
        self.setStyleSheet(f"""
            QProgressBar {{
                border: none;
                border-radius: 4px;
                background-color: #1e293b;
                text-align: center;
                color: #ffffff;
                font-weight: 600;
                font-size: 9pt;
            }}
            QProgressBar::chunk {{
                border-radius: 4px;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {self._color}, stop:1 {lighter_color});
            }}
        """)
        
    def setColor(self, color):
        """Set progress bar color"""
        self._color = color
        self._apply_style()

class IconButton(QPushButton):
    """Icon button with Intel dark theme styling"""
    
    def __init__(self, icon="", tooltip="", parent=None):
        super().__init__(icon, parent)
        self.setToolTip(tooltip)
        self.setFixedSize(40, 40)
        self.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                border: none;
                border-radius: 8px;
                font-size: 18pt;
            }
            QPushButton:hover {
                background-color: rgba(0, 200, 255, 0.15);
            }
            QPushButton:pressed {
                background-color: rgba(0, 200, 255, 0.25);
            }
        """)

class LoadingSpinner(QWidget):
    """Animated loading spinner"""
    
    def __init__(self, parent=None, size=40):
        super().__init__(parent)
        self.angle = 0
        self.size = size
        self.setFixedSize(size, size)
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.rotate)
        
    def start(self):
        """Start spinning"""
        self.timer.start(50)
        self.show()
    
    def stop(self):
        """Stop spinning"""
        self.timer.stop()
        self.hide()
    
    def rotate(self):
        """Rotate the spinner"""
        self.angle = (self.angle + 30) % 360
        self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        painter.translate(self.size // 2, self.size // 2)
        painter.rotate(self.angle)
        
        for i in range(8):
            alpha = int(255 * (i + 1) / 8)
            color = QColor(0, 200, 255, alpha)  # Intel cyan
            painter.setPen(QPen(color, 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(0, -self.size // 3, 0, int(-self.size / 2.5))
            painter.rotate(45)

class ToggleSwitch(QWidget):
    """Modern toggle switch"""
    
    toggled = pyqtSignal(bool)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(60, 30)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._checked = False
        self._circle_position = 3
        
        # Animation
        self.animation = QPropertyAnimation(self, b"circlePosition")
        self.animation.setDuration(200)
        self.animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
    
    def isChecked(self):
        return self._checked
    
    def setChecked(self, checked):
        if self._checked != checked:
            self._checked = checked
            self.animate_toggle()
            self.toggled.emit(checked)
    
    def animate_toggle(self):
        self.animation.stop()
        start = self._circle_position
        end = 33 if self._checked else 3
        self.animation.setStartValue(start)
        self.animation.setEndValue(end)
        self.animation.start()
    
    @pyqtProperty(int)
    def circlePosition(self):
        return self._circle_position
    
    @circlePosition.setter
    def circlePosition(self, pos):
        self._circle_position = pos
        self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Draw background with Intel colors
        if self._checked:
            brush = QBrush(QColor("#00b4d8"))  # Intel cyan when on
        else:
            brush = QBrush(QColor("#3a4a5a"))  # Dark gray when off
        
        painter.setBrush(brush)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(0, 0, 60, 30, 15, 15)
        
        if self.hasFocus():
            painter.setPen(QColor("#FFFFFF"))
            painter.drawRoundedRect(1, 1, 58, 28, 14, 14)
        # Draw circle
        painter.setBrush(QBrush(QColor("#FFFFFF")))
        painter.drawEllipse(self._circle_position, 3, 24, 24)
    
    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Space:
            if not event.isAutoRepeat():
                self.setChecked(not self._checked)
            event.accept()
            return
        super().keyPressEvent(event)

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        self.setChecked(not self._checked)
        super().mousePressEvent(event)
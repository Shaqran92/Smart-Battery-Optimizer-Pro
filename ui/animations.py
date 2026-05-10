from PyQt6.QtCore import QPropertyAnimation, QEasingCurve, QParallelAnimationGroup, QSequentialAnimationGroup, pyqtProperty
from PyQt6.QtWidgets import QWidget, QGraphicsOpacityEffect

class FadeAnimation:
    """Fade in/out animation helper"""
    
    @staticmethod
    def fadeIn(widget, duration=300, on_finished=None):
        """Fade in widget"""
        effect = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(effect)
        
        animation = QPropertyAnimation(effect, b"opacity")
        animation.setDuration(duration)
        animation.setStartValue(0)
        animation.setEndValue(1)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        
        if on_finished:
            animation.finished.connect(on_finished)
        
        animation.start()
        return animation
    
    @staticmethod
    def fadeOut(widget, duration=300, on_finished=None):
        """Fade out widget"""
        effect = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(effect)
        
        animation = QPropertyAnimation(effect, b"opacity")
        animation.setDuration(duration)
        animation.setStartValue(1)
        animation.setEndValue(0)
        animation.setEasingCurve(QEasingCurve.Type.InCubic)
        
        if on_finished:
            animation.finished.connect(on_finished)
        
        animation.start()
        return animation

class SlideAnimation:
    """Slide animation helper"""
    
    @staticmethod
    def slideIn(widget, direction="left", duration=400):
        """Slide in widget from direction"""
        animation = QPropertyAnimation(widget, b"geometry")
        animation.setDuration(duration)
        animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        
        start_rect = widget.geometry()
        end_rect = widget.geometry()
        
        if direction == "left":
            start_rect.moveLeft(-widget.width())
        elif direction == "right":
            start_rect.moveLeft(widget.parent().width())
        elif direction == "top":
            start_rect.moveTop(-widget.height())
        elif direction == "bottom":
            start_rect.moveTop(widget.parent().height())
        
        animation.setStartValue(start_rect)
        animation.setEndValue(end_rect)
        animation.start()
        
        return animation

class BounceAnimation:
    """Bounce animation helper"""
    
    @staticmethod
    def bounce(widget, duration=600):
        """Bounce animation"""
        start_rect = widget.geometry()
        
        # Create animation group
        group = QSequentialAnimationGroup()
        
        # Up
        anim1 = QPropertyAnimation(widget, b"geometry")
        anim1.setDuration(duration // 3)
        anim1.setEasingCurve(QEasingCurve.Type.OutCubic)
        up_rect = start_rect.adjusted(0, -20, 0, -20)
        anim1.setStartValue(start_rect)
        anim1.setEndValue(up_rect)
        
        # Down
        anim2 = QPropertyAnimation(widget, b"geometry")
        anim2.setDuration(duration // 3)
        anim2.setEasingCurve(QEasingCurve.Type.InCubic)
        anim2.setStartValue(up_rect)
        anim2.setEndValue(start_rect)
        
        # Small bounce
        anim3 = QPropertyAnimation(widget, b"geometry")
        anim3.setDuration(duration // 3)
        anim3.setEasingCurve(QEasingCurve.Type.OutCubic)
        small_up = start_rect.adjusted(0, -5, 0, -5)
        anim3.setStartValue(start_rect)
        anim3.setEndValue(small_up)
        
        # Final
        anim4 = QPropertyAnimation(widget, b"geometry")
        anim4.setDuration(duration // 6)
        anim4.setStartValue(small_up)
        anim4.setEndValue(start_rect)
        
        group.addAnimation(anim1)
        group.addAnimation(anim2)
        group.addAnimation(anim3)
        group.addAnimation(anim4)
        group.start()
        
        return group

class ScaleAnimation:
    """Scale animation helper"""
    
    @staticmethod
    def pulse(widget, duration=300):
        """Pulse animation"""
        animation = QPropertyAnimation(widget, b"size")
        animation.setDuration(duration)
        animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        
        start_size = widget.size()
        scaled_size = start_size * 1.1
        
        animation.setStartValue(start_size)
        animation.setEndValue(scaled_size)
        animation.setLoopCount(2)
        animation.start()
        
        return animation
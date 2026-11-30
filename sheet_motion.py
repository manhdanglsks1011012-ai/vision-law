"""Short cached crossfades; document widgets remain live and keyboard-accessible."""
from functools import wraps
from PyQt6.QtCore import Qt,QPropertyAnimation,QEasingCurve
from PyQt6.QtWidgets import QLabel,QGraphicsOpacityEffect

class SheetMotion(QLabel):
    def __init__(self,window):
        super().__init__(window);self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents);self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setStyleSheet('background:transparent;border:none;padding:0;');self.setScaledContents(True)
        self.effect=QGraphicsOpacityEffect(self);self.setGraphicsEffect(self.effect)
        self.animation=QPropertyAnimation(self.effect,b'opacity',self);self.animation.setDuration(145);self.animation.setEasingCurve(QEasingCurve.Type.OutCubic);self.animation.finished.connect(self.clear_motion);self.hide()
    def clear_motion(self):self.hide();self.clear()
    def play(self,pixmap,rect):
        self.animation.stop();self.setPixmap(pixmap);self.setGeometry(rect);self.effect.setOpacity(1);self.show();self.raise_()
        self.animation.setStartValue(1.);self.animation.setEndValue(0.);self.animation.start()

def smooth_sheet(method):
    @wraps(method)
    def run(self,*args,**kwargs):
        outer=not self._motion_depth;image=None
        if outer and self.window.isVisible() and not getattr(self.window,'_relocating',False):
            surface=self.area if self.area.isVisible() else self.window.centralWidget()
            image=surface.grab();rect=surface.geometry()
        self._motion_depth+=1
        try:return method(self,*args,**kwargs)
        finally:
            self._motion_depth-=1
            if outer and image is not None and not image.isNull():self.motion.play(image,rect)
    return run

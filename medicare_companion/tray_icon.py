import threading
import pystray
from PIL import Image, ImageDraw

class SystemTrayIcon:
    def __init__(self, app):
        self.app = app
        self.icon = None
        self.thread = None

    def create_image(self):
        # Generate a 64x64 medical cross icon
        image = Image.new('RGBA', (64, 64), (0, 0, 0, 0))
        dc = ImageDraw.Draw(image)
        # Background dark rounded circle
        dc.ellipse((4, 4, 60, 60), fill="#0f172a")
        # Emerald border
        dc.ellipse((6, 6, 58, 58), fill=None, outline="#10b981", width=3)
        # Cross shape in white
        dc.rectangle((27, 18, 37, 46), fill="#10b981") # Vertical
        dc.rectangle((18, 27, 46, 37), fill="#10b981") # Horizontal
        return image

    def on_show(self, icon=None, item=None):
        self.app.after(0, self.app.restore_from_tray)

    def on_hide(self, icon=None, item=None):
        self.app.after(0, self.app.minimize_to_tray)

    def on_exit(self, icon=None, item=None):
        self.app.after(0, self.app.quit_app)

    def start(self):
        menu = pystray.Menu(
            pystray.MenuItem('Show App', self.on_show, default=True),
            pystray.MenuItem('Hide App', self.on_hide),
            pystray.MenuItem('Exit', self.on_exit)
        )
        
        self.icon = pystray.Icon(
            "MediCareCompanion",
            self.create_image(),
            "MediCare Companion",
            menu
        )
        
        # Start pystray in a background thread so it doesn't block the Tkinter mainloop
        self.thread = threading.Thread(target=self.icon.run, daemon=True)
        self.thread.start()

    def stop(self):
        if self.icon:
            self.icon.stop()

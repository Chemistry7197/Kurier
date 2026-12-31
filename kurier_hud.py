"""Lage des Forza-Fensters, damit das HUD genau darüber liegt."""
import ctypes
import ctypes.wintypes


def spielfenster(fenster=None):
    """Lage (x, y, Breite, Höhe) des Spielbilds oder None."""
    user = ctypes.windll.user32
    fenster = fenster or user.FindWindowW(None, "Forza Horizon 6")
    if not fenster or user.IsIconic(fenster):
        return None
    flaeche, ecke = ctypes.wintypes.RECT(), ctypes.wintypes.POINT(0, 0)
    user.GetClientRect(fenster, ctypes.byref(flaeche))
    user.ClientToScreen(fenster, ctypes.byref(ecke))
    if flaeche.right < 640 or flaeche.bottom < 360:
        return None
    return ecke.x, ecke.y, flaeche.right, flaeche.bottom

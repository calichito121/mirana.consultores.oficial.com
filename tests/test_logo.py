import unittest

from PIL import Image

from config import settings


class TestLogo(unittest.TestCase):
    def test_logo_existe_y_tiene_resolucion_suficiente(self):
        base = settings.BASE_DIR / "assets"
        for nombre, lado in (("logo_sandy_1024.png", 1024), ("logo_sandy_256.png", 256), ("logo_sandy_icono.png", 64)):
            with Image.open(base / nombre) as im:
                self.assertEqual(im.size, (lado, lado), nombre)
                self.assertEqual(im.mode, "RGBA", nombre)

    def test_logo_tiene_fondo_transparente_en_las_esquinas(self):
        with Image.open(settings.BASE_DIR / "assets" / "logo_sandy_256.png") as im:
            self.assertEqual(im.getpixel((0, 0))[3], 0)
            self.assertGreater(im.getpixel((128, 128))[3], 200)

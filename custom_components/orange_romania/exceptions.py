class EroareUtilitatiRomania(Exception):
    """Eroare de bază a integrării Orange."""


class EroareAutentificare(EroareUtilitatiRomania):
    """Autentificare eșuată."""


class EroareConectare(EroareUtilitatiRomania):
    """Eroare temporară de conectare."""


class EroareParsare(EroareUtilitatiRomania):
    """Răspuns neașteptat de la Orange."""

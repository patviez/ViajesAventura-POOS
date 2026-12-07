import re


class Passenger:
    """Persona que viaja dentro de una reserva (RF-11, RF-14, RF-16)."""
    _DOCUMENT = re.compile(r"^[A-Za-z0-9.\-]{5,20}$")

    def __init__(self, reservation_id, full_name, document_number, id=None):
        self.id = id
        self.reservation_id = reservation_id
        self.full_name = self.validate_full_name(full_name)
        self.document_number = self.validate_document(document_number)

    @staticmethod
    def validate_full_name(name):
        if not isinstance(name, str):
            raise TypeError("El nombre del pasajero debe ser texto.")
        name = name.strip()
        if not 2 <= len(name) <= 80:
            raise ValueError("El nombre del pasajero debe tener entre 2 y 80 caracteres.")
        return name

    @classmethod
    def validate_document(cls, document):
        if not isinstance(document, str) or not cls._DOCUMENT.match(document.strip()):
            raise ValueError("El documento debe tener entre 5 y 20 letras, números, puntos o guiones.")
        return document.strip().upper()

    @staticmethod
    def trip_status(progress_list):
        """RF-16: 'pending', 'traveling' o 'finished', derivado de sus etapas."""
        statuses = [p.status for p in progress_list]
        if statuses and all(s == "completed" for s in statuses):
            return "finished"
        if any(s in ("in_progress", "completed") for s in statuses):
            return "traveling"
        return "pending"

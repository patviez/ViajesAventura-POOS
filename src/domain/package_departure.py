from datetime import date


class PackageDeparture:
    """Salida de un paquete en fechas concretas, con cupos y precio propios (RF-05, RF-08)."""

    def __init__(self, package_id, start_date, end_date, total_slots, price_per_traveler,
                 available_slots=None, id=None):
        self.id = id
        self.package_id = package_id
        self.start_date, self.end_date = self.validate_dates(start_date, end_date)
        self.total_slots = self.validate_slots(total_slots)
        self.available_slots = self.total_slots if available_slots is None else available_slots
        if type(self.available_slots) is not int or not 0 <= self.available_slots <= self.total_slots:
            raise ValueError("Los cupos disponibles deben estar entre 0 y el total de cupos.")
        self.price_per_traveler = self.validate_price(price_per_traveler)

    @staticmethod
    def validate_dates(start, end):
        try:
            start_d, end_d = date.fromisoformat(start), date.fromisoformat(end)
        except (TypeError, ValueError):
            raise ValueError("Las fechas deben tener el formato AAAA-MM-DD.")
        if end_d < start_d:
            raise ValueError("La fecha de fin no puede ser anterior a la de inicio.")
        return start, end

    @staticmethod
    def validate_slots(value):
        if type(value) is not int or value < 1:
            raise ValueError("Los cupos deben ser un número entero mayor o igual a 1.")
        return value

    @staticmethod
    def validate_price(value):
        try:
            price = float(value)
        except (TypeError, ValueError):
            raise ValueError("El precio debe ser un número.")
        if price < 0:
            raise ValueError("El precio no puede ser negativo.")
        return price

    def is_available(self):
        return self.available_slots > 0

    def reserve_slots(self, travelers):
        """RF-11: si los viajeros superan los cupos, se rechaza y los cupos no cambian."""
        if travelers > self.available_slots:
            raise ValueError("No hay cupos suficientes para esta salida.")
        self.available_slots -= travelers

    def release_slots(self, travelers):
        """RF-15: al cancelar una reserva, los cupos vuelven a la salida."""
        if self.available_slots + travelers > self.total_slots:
            raise ValueError("Los cupos liberados superan el total de la salida.")
        self.available_slots += travelers

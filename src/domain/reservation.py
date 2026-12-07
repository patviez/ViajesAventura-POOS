class Reservation:
    STATUSES = ("confirmed", "cancelled")

    def __init__(self, user_id, departure_id, reservation_date, travelers,
                 price_per_traveler, total_paid, status="confirmed", id=None):
        self.id = id
        self.user_id = user_id
        self.departure_id = departure_id
        self.reservation_date = reservation_date
        self.travelers = self.validate_travelers(travelers)
        self.price_per_traveler = price_per_traveler  # precio contratado (histórico)
        self.total_paid = total_paid
        if status not in self.STATUSES:
            raise ValueError("Estado de reserva no permitido.")
        self.status = status
        self.passengers = []

    @staticmethod
    def validate_travelers(value):
        if type(value) is not int or value <= 0:
            raise ValueError("El número de viajeros debe ser un entero mayor que 0.")
        return value

    def calculate_total(self):
        """RF-11: monto = precio por viajero de la salida x número de viajeros."""
        return self.price_per_traveler * self.travelers

    def add_passenger(self, passenger):
        if len(self.passengers) >= self.travelers:
            raise ValueError("Ya se registraron todos los pasajeros de la reserva.")
        if any(p.document_number == passenger.document_number for p in self.passengers):
            raise ValueError("El documento del pasajero está repetido en la reserva.")
        self.passengers.append(passenger)

    def validate_passengers(self):
        if len(self.passengers) != self.travelers:
            raise ValueError("Debe registrar un pasajero por cada viajero.")

    def cancel(self):
        """RF-15: la reserva se cancela y sus cupos se devuelven a la salida."""
        if self.status == "cancelled":
            raise ValueError("La reserva ya está cancelada.")
        self.status = "cancelled"

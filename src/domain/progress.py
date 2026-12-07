class PassengerProgress:
    """Avance de un pasajero en una etapa (destino) de su viaje (RF-13, RF-14)."""
    STATUSES = ("pending", "in_progress", "completed")

    def __init__(self, passenger_id, destination_id, status="pending",
                 registered_date=None, registered_by=None, id=None):
        if status not in self.STATUSES:
            raise ValueError("Estado de avance no permitido.")
        self.id = id
        self.passenger_id = passenger_id
        self.destination_id = destination_id
        self.status = status
        self.registered_date = registered_date
        self.registered_by = registered_by  # id del administrador responsable

    @staticmethod
    def _require_date(date):
        if not date:
            raise ValueError("Debe indicar la fecha del avance.")
        return date

    def start(self, date, registered_by):
        if self.status == "completed":
            raise ValueError("La etapa ya fue completada.")
        self.status = "in_progress"
        self.registered_date = self._require_date(date)
        self.registered_by = registered_by

    def complete(self, date, registered_by):
        self.status = "completed"
        self.registered_date = self._require_date(date)
        self.registered_by = registered_by

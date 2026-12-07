class Package:
    """Paquete turístico: itinerario reutilizable (destinos en orden de visita).

    Las fechas, los cupos y el precio viven en PackageDeparture (una salida concreta).
    """
    MIN_DESTINATIONS = 2

    def __init__(self, name, id=None):
        self.id = id
        self.name = self.validate_name(name)
        self.destinations = []  # lista ordenada de Destination (orden de visita)

    @staticmethod
    def validate_name(name):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("El nombre del paquete no puede estar vacío.")
        if len(name.strip()) > 80:
            raise ValueError("El nombre del paquete admite como máximo 80 caracteres.")
        return name.strip()

    def add_destination(self, destination):
        """RF-05: solo se agregan destinos activos y sin repetir."""
        if not destination.active:
            raise ValueError("No se puede agregar un destino retirado a un paquete.")
        if any(d.id == destination.id for d in self.destinations):
            raise ValueError("El destino ya está en el paquete.")
        self.destinations.append(destination)

    def validate_itinerary(self):
        if len(self.destinations) < self.MIN_DESTINATIONS:
            raise ValueError(f"El paquete debe tener al menos {self.MIN_DESTINATIONS} destinos.")

    def calculate_total_cost(self):
        """RF-06: suma de los costos base de sus destinos."""
        return sum(destination.base_cost for destination in self.destinations)

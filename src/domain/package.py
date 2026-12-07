class Package:




    MIN_DESTINATIONS = 2

    def __init__(self, name, id=None):
        self.id = id
        self.name = self.validate_name(name)
        self.destinations = []

    @staticmethod
    def validate_name(name):
        if not isinstance(name, str) or not name.strip():
            raise ValueError("El nombre del paquete no puede estar vacio.")
        if len(name.strip()) > 80:
            raise ValueError("El nombre del paquete admite como maximo 80 caracteres.")
        return name.strip()

    def add_destination(self, destination):

        if not destination.active:
            raise ValueError("No se puede agregar un destino retirado a un paquete.")
        if any(d.id == destination.id for d in self.destinations):
            raise ValueError("El destino ya esta en el paquete.")
        self.destinations.append(destination)

    def validate_itinerary(self):
        if len(self.destinations) < self.MIN_DESTINATIONS:
            raise ValueError(f"El paquete debe tener al menos {self.MIN_DESTINATIONS} destinos.")

    def calculate_total_cost(self):

        return sum(destination.base_cost for destination in self.destinations)

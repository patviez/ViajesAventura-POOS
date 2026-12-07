class PackageDestination:
    """Clase de asociación entre Package y Destination (tabla package_destinations)."""

    def __init__(self, package_id, destination_id, visit_order):
        self.package_id = package_id
        self.destination_id = destination_id
        self.visit_order = self.validate_order(visit_order)

    @staticmethod
    def validate_order(value):
        if type(value) is not int or value < 1:
            raise ValueError("El orden de visita debe ser un entero mayor o igual a 1.")
        return value

import math


class Destination:
    def __init__(self, name, description, activities, base_cost, id=None, active=True):
        self.id = id
        self.name = self.validate_text(name, "El nombre", 80)
        self.description = self.validate_text(description, "La descripcion", 500)
        self.activities = self.validate_text(activities, "Las actividades", 500)
        self.base_cost = self.validate_cost(base_cost)
        self.active = bool(active)

    @staticmethod
    def validate_text(value, label, max_length):
        if not isinstance(value, str):
            raise TypeError(f"{label} debe ser texto.")
        value = value.strip()
        if not value:
            raise ValueError(f"{label} no puede estar vacio.")
        if len(value) > max_length:
            raise ValueError(f"{label} admite como maximo {max_length} caracteres.")
        return value

    @staticmethod
    def validate_cost(value):
        try:
            cost = float(value)
        except (TypeError, ValueError):
            raise ValueError("El costo base debe ser un numero.")
        if not math.isfinite(cost):
            raise ValueError("El costo base debe ser un numero valido.")
        if cost < 0:
            raise ValueError("El costo base no puede ser negativo.")
        return cost

    def retire(self):

        if not self.active:
            raise ValueError("El destino ya esta retirado.")
        self.active = False

    def __str__(self):
        state = "" if self.active else " (retirado)"
        return f"[{self.id}] {self.name}{state} - ${self.base_cost:,.0f} | {self.activities}"

"""Modelos de lectura: filas que combinan varias tablas para mostrarlas al usuario."""
from dataclasses import dataclass, field

STATUS_ES = {"confirmed": "Confirmada", "cancelled": "Cancelada",
             "pending": "Pendiente", "in_progress": "En curso", "completed": "Completada",
             "traveling": "Viajando", "finished": "Finalizado"}


def money(value):
    return f"${value:,.0f}"


@dataclass
class OfferRow:
    """Una salida programada con su paquete (RF-08)."""
    departure_id: int
    package_id: int
    package_name: str
    itinerary: str
    start_date: str
    end_date: str
    total_slots: int
    available_slots: int
    price_per_traveler: float

    @property
    def is_available(self):
        return self.available_slots > 0

    def __str__(self):
        slots = (f"cupos {self.available_slots}/{self.total_slots}" if self.is_available
                 else "NO DISPONIBLE (sin cupos)")
        return (f"[Salida {self.departure_id}] {self.package_name} | {self.itinerary} | "
                f"{self.start_date} a {self.end_date} | {money(self.price_per_traveler)} por viajero | {slots}")


@dataclass
class ReservationRow:
    id: int
    user_id: int
    client_name: str
    departure_id: int
    package_name: str
    start_date: str
    end_date: str
    reservation_date: str
    travelers: int
    price_per_traveler: float
    total_paid: float
    status: str

    def describe(self, show_client=False):
        client = f" | Cliente: {self.client_name}" if show_client else ""
        return (f"[Reserva {self.id}] {self.package_name} | salida {self.start_date} a {self.end_date} | "
                f"{self.travelers} viajero(s) | {money(self.total_paid)} | "
                f"{STATUS_ES[self.status]} (reservada el {self.reservation_date}){client}")


@dataclass
class ProgressRow:
    destination_id: int
    destination_name: str
    visit_order: int
    status: str
    registered_date: str = None
    registered_by_name: str = None

    def __str__(self):
        extra = ""
        if self.registered_date:
            extra = f" - {self.registered_date}, registrado por {self.registered_by_name or 'sin dato'}"
        return f"  {self.visit_order}. {self.destination_name}: {STATUS_ES[self.status]}{extra}"


@dataclass
class PassengerRow:
    passenger_id: int
    full_name: str
    document_number: str
    reservation_id: int
    package_name: str
    start_date: str
    end_date: str
    trip_status: str

    def __str__(self):
        return (f"[Pasajero {self.passenger_id}] {self.full_name} ({self.document_number}) | "
                f"Reserva {self.reservation_id} | {self.package_name} | {self.start_date} a {self.end_date} | "
                f"{STATUS_ES[self.trip_status]}")


@dataclass
class PassengerDetail:
    passenger_id: int
    full_name: str
    document_number: str
    trip_status: str
    stages: list = field(default_factory=list)  # lista de ProgressRow


@dataclass
class ReservationDetail:
    reservation: ReservationRow
    passengers: list = field(default_factory=list)  # lista de PassengerDetail

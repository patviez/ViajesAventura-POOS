CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('admin', 'client'))
);

CREATE TABLE IF NOT EXISTS destinations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT NOT NULL,
    activities TEXT NOT NULL,
    base_cost REAL NOT NULL CHECK (base_cost >= 0),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS packages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS package_destinations (
    package_id INTEGER NOT NULL,
    destination_id INTEGER NOT NULL,
    visit_order INTEGER NOT NULL CHECK (visit_order >= 1),
    PRIMARY KEY (package_id, destination_id),
    UNIQUE (package_id, visit_order),
    FOREIGN KEY (package_id) REFERENCES packages(id),
    FOREIGN KEY (destination_id) REFERENCES destinations(id)
);

CREATE TABLE IF NOT EXISTS package_departures (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    package_id INTEGER NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT NOT NULL,
    total_slots INTEGER NOT NULL CHECK (total_slots >= 1),
    available_slots INTEGER NOT NULL CHECK (available_slots >= 0),
    price_per_traveler REAL NOT NULL CHECK (price_per_traveler >= 0),
    CHECK (end_date >= start_date),
    CHECK (available_slots <= total_slots),
    FOREIGN KEY (package_id) REFERENCES packages(id)
);

CREATE TABLE IF NOT EXISTS reservations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    departure_id INTEGER NOT NULL,
    reservation_date TEXT NOT NULL,
    travelers INTEGER NOT NULL CHECK (travelers > 0),
    price_per_traveler REAL NOT NULL CHECK (price_per_traveler >= 0),
    total_paid REAL NOT NULL CHECK (total_paid >= 0),
    status TEXT NOT NULL CHECK (status IN ('confirmed', 'cancelled')),
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (departure_id) REFERENCES package_departures(id)
);

CREATE TABLE IF NOT EXISTS passengers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_id INTEGER NOT NULL,
    full_name TEXT NOT NULL,
    document_number TEXT NOT NULL,
    UNIQUE (reservation_id, document_number),
    FOREIGN KEY (reservation_id) REFERENCES reservations(id)
);

CREATE TABLE IF NOT EXISTS passenger_progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    passenger_id INTEGER NOT NULL,
    destination_id INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('pending', 'in_progress', 'completed')),
    registered_date TEXT,
    registered_by INTEGER,
    UNIQUE (passenger_id, destination_id),
    CHECK (status = 'pending' OR registered_date IS NOT NULL),
    FOREIGN KEY (passenger_id) REFERENCES passengers(id),
    FOREIGN KEY (destination_id) REFERENCES destinations(id),
    FOREIGN KEY (registered_by) REFERENCES users(id)
);

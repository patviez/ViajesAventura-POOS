CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(80) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(10) NOT NULL,
    CONSTRAINT chk_users_role CHECK (role IN ('admin', 'client'))
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS destinations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(80) NOT NULL,
    description VARCHAR(500) NOT NULL,
    activities VARCHAR(500) NOT NULL,
    base_cost DECIMAL(12,2) NOT NULL,
    active TINYINT(1) NOT NULL DEFAULT 1,
    CONSTRAINT chk_destinations_cost CHECK (base_cost >= 0),
    CONSTRAINT chk_destinations_active CHECK (active IN (0, 1))
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS packages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(80) NOT NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS package_destinations (
    package_id INT NOT NULL,
    destination_id INT NOT NULL,
    visit_order INT NOT NULL,
    PRIMARY KEY (package_id, destination_id),
    UNIQUE (package_id, visit_order),
    CONSTRAINT chk_pd_order CHECK (visit_order >= 1),
    FOREIGN KEY (package_id) REFERENCES packages(id),
    FOREIGN KEY (destination_id) REFERENCES destinations(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS package_departures (
    id INT AUTO_INCREMENT PRIMARY KEY,
    package_id INT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    total_slots INT NOT NULL,
    available_slots INT NOT NULL,
    price_per_traveler DECIMAL(12,2) NOT NULL,
    CONSTRAINT chk_dep_dates CHECK (end_date >= start_date),
    CONSTRAINT chk_dep_total CHECK (total_slots >= 1),
    CONSTRAINT chk_dep_available CHECK (available_slots >= 0 AND available_slots <= total_slots),
    CONSTRAINT chk_dep_price CHECK (price_per_traveler >= 0),
    FOREIGN KEY (package_id) REFERENCES packages(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS reservations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    departure_id INT NOT NULL,
    reservation_date DATE NOT NULL,
    travelers INT NOT NULL,
    price_per_traveler DECIMAL(12,2) NOT NULL,
    total_paid DECIMAL(12,2) NOT NULL,
    status VARCHAR(10) NOT NULL,
    CONSTRAINT chk_res_travelers CHECK (travelers > 0),
    CONSTRAINT chk_res_price CHECK (price_per_traveler >= 0),
    CONSTRAINT chk_res_total CHECK (total_paid >= 0),
    CONSTRAINT chk_res_status CHECK (status IN ('confirmed', 'cancelled')),
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (departure_id) REFERENCES package_departures(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS passengers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    reservation_id INT NOT NULL,
    full_name VARCHAR(80) NOT NULL,
    document_number VARCHAR(20) NOT NULL,
    UNIQUE (reservation_id, document_number),
    FOREIGN KEY (reservation_id) REFERENCES reservations(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS passenger_progress (
    id INT AUTO_INCREMENT PRIMARY KEY,
    passenger_id INT NOT NULL,
    destination_id INT NOT NULL,
    status VARCHAR(12) NOT NULL,
    registered_date DATE NULL,
    registered_by INT NULL,
    UNIQUE (passenger_id, destination_id),
    CONSTRAINT chk_pp_status CHECK (status IN ('pending', 'in_progress', 'completed')),
    CONSTRAINT chk_pp_date CHECK (status = 'pending' OR registered_date IS NOT NULL),
    FOREIGN KEY (passenger_id) REFERENCES passengers(id),
    FOREIGN KEY (destination_id) REFERENCES destinations(id),
    FOREIGN KEY (registered_by) REFERENCES users(id)
) ENGINE=InnoDB;

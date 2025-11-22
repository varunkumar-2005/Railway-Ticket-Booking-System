-- ============================================================
-- 🚆 RAILWAY BOOKING SYSTEM (FINAL RESET VERSION)
-- Admin Login:
--   Email: admin@example.com
--   Password: varun2005
-- ============================================================

DROP DATABASE IF EXISTS railway_booking;
CREATE DATABASE railway_booking;
USE railway_booking;

-- ============================
-- USERS TABLE
-- ============================
CREATE TABLE users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(150) UNIQUE,
    phone VARCHAR(20),
    password VARCHAR(255),              
    is_admin TINYINT(1) DEFAULT 0,      
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ============================
-- TRAINS TABLE
-- ============================
CREATE TABLE trains (
    train_id INT AUTO_INCREMENT PRIMARY KEY,
    train_name VARCHAR(150) NOT NULL,
    train_type VARCHAR(50) DEFAULT 'Normal', 
    source VARCHAR(100) NOT NULL,
    destination VARCHAR(100) NOT NULL,
    departure_time TIME,
    arrival_time TIME,
    base_price DECIMAL(10,2) DEFAULT 500.00,
    total_seats INT NOT NULL DEFAULT 0,
    available_seats INT NOT NULL DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_route (source, destination)
) ENGINE=InnoDB;

-- ============================
-- STATIONS TABLE (Optional)
-- ============================
CREATE TABLE stations (
    station_id INT AUTO_INCREMENT PRIMARY KEY,
    station_name VARCHAR(150) NOT NULL,
    city VARCHAR(100)
) ENGINE=InnoDB;

-- ============================
-- BOOKINGS TABLE
-- ============================
CREATE TABLE bookings (
    booking_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    train_id INT NOT NULL,
    seats_booked INT NOT NULL DEFAULT 1,
    journey_date DATE NOT NULL,
    booking_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    status ENUM('PENDING','CONFIRMED','CANCELLED') DEFAULT 'PENDING',
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (train_id) REFERENCES trains(train_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ============================
-- TICKETS TABLE
-- ============================
CREATE TABLE tickets (
    ticket_id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL,
    pnr VARCHAR(30) UNIQUE,
    issue_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    seat_info VARCHAR(100),
    status VARCHAR(30) DEFAULT 'PENDING',
    FOREIGN KEY (booking_id) REFERENCES bookings(booking_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ============================
-- PAYMENTS TABLE
-- ============================
CREATE TABLE payments (
    payment_id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    method VARCHAR(50),
    status ENUM('PENDING','SUCCESS','FAILED','REFUNDED') DEFAULT 'PENDING',
    payment_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (booking_id) REFERENCES bookings(booking_id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ============================
-- STORED FUNCTION: Calculate Final Price
-- ============================
DELIMITER $$
CREATE FUNCTION FN_CalculateFinalPrice(p_base_amount DECIMAL(10,2), p_train_id INT)
RETURNS DECIMAL(10,2) DETERMINISTIC
BEGIN
    DECLARE v_type VARCHAR(50);
    DECLARE v_final DECIMAL(10,2);

    SELECT train_type INTO v_type FROM trains WHERE train_id = p_train_id LIMIT 1;

    SET v_final = p_base_amount;

    IF v_type = 'Superfast' THEN
        SET v_final = ROUND(v_final * 1.10, 2);
    END IF;

    RETURN v_final;
END$$
DELIMITER ;

-- ============================
-- STORED PROCEDURE: Book Ticket
-- ============================
DELIMITER $$
CREATE PROCEDURE SP_BookTicket(
    IN p_user_id INT,
    IN p_train_id INT,
    IN p_seats INT,
    IN p_journey_date DATE,
    IN p_amount DECIMAL(10,2),
    IN p_payment_method VARCHAR(50),
    OUT p_booking_id INT
)
BEGIN
    DECLARE v_available INT DEFAULT 0;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        SET p_booking_id = -1;
    END;

    START TRANSACTION;

    SELECT available_seats INTO v_available 
    FROM trains WHERE train_id = p_train_id FOR UPDATE;

    IF v_available < p_seats THEN
        SET p_booking_id = -2;
        ROLLBACK;
    ELSE
        INSERT INTO bookings (user_id, train_id, seats_booked, journey_date, status)
        VALUES (p_user_id, p_train_id, p_seats, p_journey_date, 'PENDING');
        SET p_booking_id = LAST_INSERT_ID();

        INSERT INTO tickets (booking_id, seat_info, status)
        VALUES (p_booking_id, CONCAT('Seats:', p_seats), 'PENDING');

        INSERT INTO payments (booking_id, amount, method, status)
        VALUES (p_booking_id, p_amount, p_payment_method, 'PENDING');

        UPDATE trains 
        SET available_seats = available_seats - p_seats 
        WHERE train_id = p_train_id;

        COMMIT;
    END IF;
END$$
DELIMITER ;

-- ============================
-- TRIGGER: Confirm Booking after Payment Success
-- ============================
DELIMITER $$
CREATE TRIGGER TR_ConfirmBooking
AFTER UPDATE ON payments
FOR EACH ROW
BEGIN
    IF NEW.status = 'SUCCESS' AND OLD.status <> 'SUCCESS' THEN
        UPDATE bookings 
        SET status = 'CONFIRMED' 
        WHERE booking_id = NEW.booking_id;

        IF (SELECT COUNT(*) 
            FROM tickets 
            WHERE booking_id = NEW.booking_id 
            AND pnr IS NOT NULL AND pnr <> '') = 0
        THEN
            UPDATE tickets
            SET pnr = CONCAT('PNR', NEW.booking_id, DATE_FORMAT(NOW(), '%H%i%s')),
                status = 'CONFIRMED',
                issue_date = NOW()
            WHERE booking_id = NEW.booking_id;
        ELSE
            UPDATE tickets 
            SET status = 'CONFIRMED', issue_date = NOW() 
            WHERE booking_id = NEW.booking_id;
        END IF;
    END IF;
END$$
DELIMITER ;

-- ============================
-- INSERT DEFAULT ADMIN
-- ============================
INSERT INTO users (name, email, phone, password, is_admin)
VALUES (
    'Admin',
    'admin@example.com',
    '+911234567890',
    SHA2('varun2005', 256),
    1
);

-- ============================
-- SAMPLE TRAINS DATA
-- ============================
INSERT INTO trains (train_name, train_type, source, destination, departure_time, arrival_time, base_price, total_seats, available_seats)
VALUES
('Chennai Express','Normal','Chennai','Bangalore','08:00:00','13:00:00',500.00,100,100),
('Shatabdi Express','Superfast','Chennai','Bangalore','06:00:00','10:30:00',700.00,120,120),
('Udayan Express','Normal','Bangalore','Hyderabad','09:00:00','17:00:00',650.00,90,90);

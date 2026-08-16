-- Crear tablas
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS accounts (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    account_number VARCHAR(20) UNIQUE NOT NULL,
    balance DECIMAL(10,2) DEFAULT 0.00
);

CREATE TABLE IF NOT EXISTS transactions (
    id SERIAL PRIMARY KEY,
    from_account_id INTEGER REFERENCES accounts(id),
    to_account_id INTEGER REFERENCES accounts(id),
    amount DECIMAL(10,2) NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    type VARCHAR(20) NOT NULL,
    purchase_id INTEGER
);

CREATE TABLE IF NOT EXISTS purchases (
    id SERIAL PRIMARY KEY,
    account_id INTEGER REFERENCES accounts(id),
    amount DECIMAL(10,2) NOT NULL,
    merchant VARCHAR(100),
    status VARCHAR(20) DEFAULT 'authorized',
    reference VARCHAR(50) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insertar datos de prueba
INSERT INTO users (username, password_hash) VALUES 
    ('admin', 'admin123'),
    ('cliente1', '123456');

INSERT INTO accounts (user_id, account_number, balance) VALUES 
    (1, 'ACC001', 5000.00),
    (2, 'ACC002', 3000.00);

-- Insertar transacciones de ejemplo
INSERT INTO transactions (from_account_id, to_account_id, amount, type) VALUES 
    (1, 2, 500.00, 'transfer'),
    (2, 1, 200.00, 'transfer');

-- Insertar compras de ejemplo
INSERT INTO purchases (account_id, amount, merchant, status, reference) VALUES 
    (1, 150.00, 'Supermercado Central', 'confirmed', 'REF-001'),
    (1, 75.50, 'Gasolinera', 'authorized', 'REF-002'),
    (2, 300.00, 'Tienda Online', 'cancelled', 'REF-003');

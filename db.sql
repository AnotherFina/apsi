CREATE DATABASE supermarket;
USE supermarket;

CREATE TABLE products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100),
    price INT,
    stock INT,
    expired_date DATE
);

CREATE TABLE waste_log (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT,
    reason VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

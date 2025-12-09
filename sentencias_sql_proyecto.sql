CREATE DATABASE cobro_clientes;
USE cobro_clientes;

CREATE TABLE tipos_cliente (
    codigo VARCHAR(10) PRIMARY KEY,
    descripcion VARCHAR(100) NOT NULL
);

CREATE TABLE clientes (
    id INT PRIMARY KEY AUTO_INCREMENT,
    nombre VARCHAR(100),
    tipo_cliente VARCHAR(10),
    FOREIGN KEY (tipo_cliente) REFERENCES tipos_cliente(codigo)
);

CREATE TABLE documentos_venta (
    id INT PRIMARY KEY AUTO_INCREMENT,
    id_cliente INT,
    tipo_cliente VARCHAR(10),
    fecha DATE,
    total DECIMAL(10,2),
    estado VARCHAR(10),
    tipo_doc VARCHAR(10),
    FOREIGN KEY (id_cliente) REFERENCES clientes(id),
    FOREIGN KEY (tipo_cliente) REFERENCES tipos_cliente(codigo)
);

CREATE TABLE movimientos_cliente (
    id INT PRIMARY KEY AUTO_INCREMENT,
    id_documento INT,
    tipo_cliente VARCHAR(10),
    importe_pendiente DECIMAL(10,2),
    fecha DATE,
    FOREIGN KEY (id_documento) REFERENCES documentos_venta(id)
);

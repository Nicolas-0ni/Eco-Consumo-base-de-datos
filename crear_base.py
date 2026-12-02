import mysql.connector
from app import DB_CONFIG

config = {k: v for k, v in DB_CONFIG.items() if k != "database"}

conexion = mysql.connector.connect(**config)
cursor = conexion.cursor()

cursor.execute(
    "CREATE DATABASE IF NOT EXISTS eco_consumo "
    "CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci"
)
cursor.execute("USE eco_consumo")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS usuarios (
      id INT AUTO_INCREMENT PRIMARY KEY,
      email VARCHAR(100) NOT NULL UNIQUE,
      password VARCHAR(255) NOT NULL
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS recuperacion_password (
      id INT AUTO_INCREMENT PRIMARY KEY,
      usuario_id INT NOT NULL,
      token VARCHAR(64) NOT NULL,
      expira DATETIME NOT NULL,
      FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
    )
""")

conexion.commit()

cursor.execute("SHOW TABLES")
print("Tablas creadas:", [fila[0] for fila in cursor.fetchall()])

cursor.close()
conexion.close()
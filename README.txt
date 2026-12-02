Eco Consumo: recuperación de contraseña (Flask y MySQL)

Cómo ponerlo a andar

1. Tener MySQL instalado y encendido.
2. Instalar las librerías: python -m pip install -r requirements.txt
3. Indicar la contraseña de MySQL (en PowerShell): $env:DB_PASSWORD="tu-contraseña"
4. Crear la base y las tablas: python crear_base.py
5. Arrancar la aplicación: python app.py
6. Abrir http://127.0.0.1:5000

Flujo de recuperación

1. Ruta /olvide-password: SELECT del email, DELETE de tokens viejos, INSERT del token nuevo.
2. Ruta /reset/token: SELECT del token (que no haya vencido), UPDATE de la contraseña, DELETE del token usado.
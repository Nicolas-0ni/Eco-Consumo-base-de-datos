"""
Eco Consumo - Recuperación de contraseña con Flask y MySQL.

Consultas que usa el proyecto:
  SELECT: buscar usuarios y validar tokens
  INSERT: registrar usuarios y guardar tokens de recuperación
  UPDATE: cambiar la contraseña
  DELETE: borrar los tokens ya usados
"""

import os
import secrets

import mysql.connector
from flask import (Flask, flash, redirect, render_template, request,
                   send_from_directory, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY", "cambiar-esta-clave")

DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT", 3306)),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": os.environ.get("DB_NAME", "eco_consumo"),
}

MODO_DEMO = True

MINUTOS_DE_VALIDEZ = 30


def obtener_conexion():
    """Abre una conexión nueva con MySQL."""
    return mysql.connector.connect(**DB_CONFIG)


def consultar_uno(sql, params=()):
    """Ejecuta un SELECT y devuelve una sola fila (un diccionario) o None.
    Los %s se reemplazan por los valores de params, así MySQL los trata
    como datos y no como código (evita la inyección SQL)."""
    conexion = obtener_conexion()
    cursor = conexion.cursor(dictionary=True)
    try:
        cursor.execute(sql, params)
        return cursor.fetchone()
    finally:
        cursor.close()
        conexion.close()


def modificar(sql, params=()):
    """Ejecuta un INSERT, UPDATE o DELETE y confirma los cambios.
    Sin commit los cambios no se guardan."""
    conexion = obtener_conexion()
    cursor = conexion.cursor()
    try:
        cursor.execute(sql, params)
        conexion.commit()
        return cursor.lastrowid
    finally:
        cursor.close()
        conexion.close()


@app.route("/style.css")
def estilos():
    """Entrega el archivo style.css que está al lado de app.py."""
    return send_from_directory(app.root_path, "style.css")


@app.route("/")
def inicio():
    if "usuario_id" not in session:
        return redirect(url_for("login"))
    return render_template("inicio.html", email=session["email"])


@app.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        repetir = request.form["repetir"]

        if len(password) < 6:
            flash("La contraseña debe tener al menos 6 caracteres.", "error")
        elif password != repetir:
            flash("Las contraseñas no coinciden.", "error")
        elif consultar_uno("SELECT id FROM usuarios WHERE email = %s", (email,)):
            flash("Ese email ya tiene una cuenta.", "error")
        else:
            modificar(
                "INSERT INTO usuarios (email, password) VALUES (%s, %s)",
                (email, generate_password_hash(password)),
            )
            flash("Cuenta creada. Ya podés iniciar sesión.", "ok")
            return redirect(url_for("login"))

    return render_template("registro.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        usuario = consultar_uno(
            "SELECT id, email, password FROM usuarios WHERE email = %s", (email,)
        )

        if usuario and check_password_hash(usuario["password"], password):
            session["usuario_id"] = usuario["id"]
            session["email"] = usuario["email"]
            return redirect(url_for("inicio"))

        flash("Email o contraseña incorrectos.", "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/olvide-password", methods=["GET", "POST"])
def olvide_password():
    enlace = None
    enviado = False

    if request.method == "POST":
        email = request.form["email"].strip().lower()
        enviado = True

        usuario = consultar_uno("SELECT id FROM usuarios WHERE email = %s", (email,))

        if usuario:
            modificar(
                "DELETE FROM recuperacion_password WHERE usuario_id = %s",
                (usuario["id"],),
            )

            token = secrets.token_urlsafe(32)
            modificar(
                "INSERT INTO recuperacion_password (usuario_id, token, expira) "
                "VALUES (%s, %s, DATE_ADD(NOW(), INTERVAL %s MINUTE))",
                (usuario["id"], token, MINUTOS_DE_VALIDEZ),
            )

            if MODO_DEMO:
                enlace = url_for("reset_password", token=token, _external=True)

    return render_template(
        "olvide.html", enviado=enviado, enlace=enlace, minutos=MINUTOS_DE_VALIDEZ
    )


@app.route("/reset/<token>", methods=["GET", "POST"])
def reset_password(token):
    registro_token = consultar_uno(
        "SELECT usuario_id FROM recuperacion_password "
        "WHERE token = %s AND expira > NOW()",
        (token,),
    )

    if not registro_token:
        flash("El enlace no es válido o ya venció. Pedí uno nuevo.", "error")
        return redirect(url_for("olvide_password"))

    if request.method == "POST":
        password = request.form["password"]
        repetir = request.form["repetir"]

        if len(password) < 6:
            flash("La contraseña debe tener al menos 6 caracteres.", "error")
        elif password != repetir:
            flash("Las contraseñas no coinciden.", "error")
        else:
            modificar(
                "UPDATE usuarios SET password = %s WHERE id = %s",
                (generate_password_hash(password), registro_token["usuario_id"]),
            )
            modificar(
                "DELETE FROM recuperacion_password WHERE usuario_id = %s",
                (registro_token["usuario_id"],),
            )
            flash("Contraseña actualizada. Iniciá sesión con la nueva.", "ok")
            return redirect(url_for("login"))

    return render_template("reset.html", token=token)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("FLASK_DEBUG", "False").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug_mode)

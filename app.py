import os
import secrets
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector

app = Flask(__name__)
# Clave utilizada para firmar las sesiones de Flask.
app.secret_key = os.getenv('SECRET_KEY') or secrets.token_hex(32)
# Categorías disponibles para clasificar los debates.
CATEGORIAS = ['LaLiga', 'Champions League', 'Fichajes', 'Selecciones', 'Debate general']

# Cada consulta abre y cierra su propia conexión.
# Ejecuta consultas parametrizadas y devuelve filas o el identificador de una inserción.
def consulta(sql, datos=(), modo='todos'):
    # Conecta con MariaDB usando la configuración del entorno.
    conexion = mysql.connector.connect(host=os.getenv('DB_HOST', '127.0.0.1'), port=int(os.getenv('DB_PORT', '3306')), user=os.getenv('DB_USER', 'root'), password=os.getenv('DB_PASSWORD', ''), database='footballtalk')
    # El cursor devuelve cada fila como un diccionario.
    cursor = conexion.cursor(dictionary=True)
    try:
        # Envía la consulta y sus parámetros por separado.
        cursor.execute(sql, datos)
        if modo == 'uno': return cursor.fetchone()
        if modo == 'todos': return cursor.fetchall()
        # Confirma los cambios para que queden guardados.
        conexion.commit()
        return cursor.lastrowid
    finally:
        # Libera los recursos utilizados por la consulta.
        cursor.close()
        conexion.close()

# Protege las páginas privadas y los formularios POST.
# Comprueba que hay una sesión iniciada antes de acceder a una ruta privada.
def privado(funcion):
    @wraps(funcion)
    def wrapper(*args, **kwargs):
        if 'uid' not in session:
            flash('Inicia sesión para continuar.', 'error')
            return redirect(url_for('login'))
        return funcion(*args, **kwargs)
    return wrapper

@app.context_processor
# Proporciona datos comunes a las plantillas, incluido el token del formulario.
def contexto():
    if 'csrf' not in session: session['csrf'] = secrets.token_hex(24)
    return dict(categorias=CATEGORIAS, csrf=session['csrf'], equipos=EQUIPOS, avatares=AVATARES)

@app.before_request
# Comprueba el token CSRF de las peticiones POST.
def comprobar_formulario():
    # Distingue la visualización del formulario de su envío.
    if request.method == 'POST' and (not session.get('csrf') or not secrets.compare_digest(session['csrf'], request.form.get('csrf', ''))):
        abort(400)

@app.errorhandler(mysql.connector.Error)
# Muestra un error controlado si falla la conexión o una consulta SQL.
def error_bd(error):
    app.logger.error('Error de base de datos: %s', error)
    return render_template('error.html', mensaje='No se ha podido completar la operación. Comprueba que MySQL está iniciado y la base de datos importada.'), 503

@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
# Devuelve una página de error con el código HTTP correspondiente.
def error_http(error):
    return render_template('error.html', mensaje={400:'Formulario no válido. Vuelve a intentarlo.',403:'No tienes permiso para realizar esta acción.',404:'No se ha encontrado la página.'}[error.code]), error.code

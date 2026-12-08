import os
import secrets
from functools import wraps
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    abort,
)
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
    conexion = mysql.connector.connect(
        host=os.getenv('DB_HOST', '127.0.0.1'),
        port=int(os.getenv('DB_PORT', '3306')),
        user=os.getenv('DB_USER', 'root'),
        password=os.getenv('DB_PASSWORD', ''),
        database='footballtalk',
    )
    # El cursor devuelve cada fila como un diccionario.
    cursor = conexion.cursor(dictionary=True)
    try:
        # Envía la consulta y sus parámetros por separado.
        cursor.execute(sql, datos)
        if modo == 'uno':
            return cursor.fetchone()
        if modo == 'todos':
            return cursor.fetchall()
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
    if 'csrf' not in session:
        session['csrf'] = secrets.token_hex(24)
    return dict(
        categorias=CATEGORIAS, csrf=session['csrf'], equipos=EQUIPOS, avatares=AVATARES
    )


@app.before_request
# Comprueba el token CSRF de las peticiones POST.
def comprobar_formulario():
    # Distingue la visualización del formulario de su envío.
    if request.method == 'POST' and (
        not session.get('csrf')
        or not secrets.compare_digest(session['csrf'], request.form.get('csrf', ''))
    ):
        abort(400)


@app.errorhandler(mysql.connector.Error)
# Muestra un error controlado si falla la conexión o una consulta SQL.
def error_bd(error):
    app.logger.error('Error de base de datos: %s', error)
    return (
        render_template(
            'error.html',
            mensaje='No se ha podido completar la operación. Comprueba que MySQL está iniciado y la base de datos importada.',
        ),
        503,
    )


@app.errorhandler(400)
@app.errorhandler(403)
@app.errorhandler(404)
# Devuelve una página de error con el código HTTP correspondiente.
def error_http(error):
    return (
        render_template(
            'error.html',
            mensaje={
                400: 'Formulario no válido. Vuelve a intentarlo.',
                403: 'No tienes permiso para realizar esta acción.',
                404: 'No se ha encontrado la página.',
            }[error.code],
        ),
        error.code,
    )


@app.route('/')
# Muestra la portada o redirige al foro si ya hay sesión.
def inicio():
    if 'uid' in session:
        return redirect(url_for('feed'))
    return render_template('inicio.html')


@app.route('/registro', methods=['GET', 'POST'])
# Valida los datos de registro y guarda la contraseña mediante un hash.
def registro():
    # Distingue la visualización del formulario de su envío.
    if request.method == 'POST':
        nombre = request.form.get('nombre', '').strip()
        email = request.form.get('email', '').strip().lower()
        clave = request.form.get('clave', '')
        equipo = request.form.get('equipo', '').strip()
        if (
            not 3 <= len(nombre) <= 40
            or '@' not in email
            or len(email) > 120
            or not 8 <= len(clave) <= 128
            or len(equipo) > 60
        ):
            flash(
                'Revisa los datos. La contraseña debe tener entre 8 y 128 caracteres.',
                'error',
            )
        else:
            try:
                consulta(
                    'INSERT INTO usuarios(nombre,email,clave,equipo) VALUES (%s,%s,%s,%s)',
                    (nombre, email, generate_password_hash(clave), equipo),
                    'escribir',
                )
                flash('Cuenta creada. Ya puedes iniciar sesión.', 'ok')
                return redirect(url_for('login'))
            except mysql.connector.IntegrityError:
                flash('El nombre o correo ya está registrado.', 'error')
    return render_template('acceso.html', registro=True)


@app.route('/login', methods=['GET', 'POST'])
# Busca al usuario y comprueba su contraseña antes de iniciar sesión.
def login():
    # Distingue la visualización del formulario de su envío.
    if request.method == 'POST':
        usuario = consulta(
            'SELECT * FROM usuarios WHERE email=%s',
            (request.form.get('email', '').strip().lower(),),
            'uno',
        )
        if usuario and check_password_hash(
            usuario['clave'], request.form.get('clave', '')
        ):
            session.clear()
            session['uid'] = usuario['id']
            session['nombre'] = usuario['nombre']
            return redirect(url_for('feed'))
        flash('Correo o contraseña incorrectos.', 'error')
    return render_template('acceso.html', registro=False)


@app.post('/salir')
# Cierra la sesión del usuario.
def salir():
    session.clear()
    return redirect(url_for('inicio'))


@app.route('/perfil', methods=['GET', 'POST'])
@privado
# Permite consultar y modificar el perfil y cambiar la contraseña.
def perfil():
    usuario = consulta('SELECT * FROM usuarios WHERE id=%s', (session['uid'],), 'uno')
    # Distingue la visualización del formulario de su envío.
    if request.method == 'POST':
        if request.form.get('tipo') == 'personalizar':
            bio = request.form.get('bio', '').strip()
            equipo = request.form.get('equipo', '')
            avatar = request.form.get('avatar', '')
            if len(bio) > 300 or equipo not in EQUIPOS or avatar not in AVATARES:
                abort(400)
            consulta(
                'UPDATE usuarios SET bio=%s,equipo=%s,avatar=%s WHERE id=%s',
                (bio, equipo, avatar, session['uid']),
                'escribir',
            )
            flash('Perfil actualizado.', 'ok')
            return redirect(url_for('perfil'))
        nueva = request.form.get('nueva', '')
        # Comprueba la contraseña actual y las condiciones de la nueva.
        if (
            not check_password_hash(usuario['clave'], request.form.get('actual', ''))
            or not 8 <= len(nueva) <= 128
            or nueva != request.form.get('confirmar')
        ):
            flash(
                'Comprueba la contraseña actual y la confirmación de la nueva (mínimo 8 caracteres).',
                'error',
            )
        else:
            consulta(
                'UPDATE usuarios SET clave=%s WHERE id=%s',
                (generate_password_hash(nueva), session['uid']),
                'escribir',
            )
            flash('Contraseña actualizada.', 'ok')
            return redirect(url_for('perfil'))
    return render_template('perfil.html', usuario=usuario)


# JOIN relaciona publicaciones, autores y número de comentarios.
@app.get('/feed')
@privado
# Obtiene publicaciones aplicando búsqueda, filtros y orden de visualización.
def feed():
    categoria = request.args.get('categoria', '')
    buscar = request.args.get('buscar', '').strip()
    # La consulta reúne publicaciones y datos de sus autores.
    sql = 'SELECT p.*, u.nombre,u.avatar,u.equipo, (SELECT COUNT(*) FROM likes_publicaciones l WHERE l.publicacion_id=p.id) AS likes, (SELECT COUNT(*) FROM comentarios c WHERE c.publicacion_id=p.id) AS total FROM publicaciones p JOIN usuarios u ON p.usuario_id=u.id WHERE 1=1'
    datos = []
    if categoria in CATEGORIAS:
        sql += ' AND p.categoria=%s'
        datos.append(categoria)
    if buscar:
        sql += ' AND (p.titulo LIKE %s OR p.contenido LIKE %s)'
        datos.extend(['%' + buscar + '%'] * 2)
    vista = request.args.get('vista', '')
    if vista == 'favoritos':
        sql += ' AND EXISTS (SELECT 1 FROM favoritos f WHERE f.publicacion_id=p.id AND f.usuario_id=%s)'
        datos.append(session['uid'])
    # Selecciona el orden según la vista solicitada.
    orden = (
        ' ORDER BY (likes+total) DESC,p.fecha DESC'
        if vista == 'tendencias'
        else ' ORDER BY p.fecha DESC,p.id DESC'
    )
    posts = consulta(sql + orden, tuple(datos))
    for p in posts:
        estado_post(p)
    tendencias = consulta(
        'SELECT p.id,p.titulo,(SELECT COUNT(*) FROM likes_publicaciones WHERE publicacion_id=p.id)+(SELECT COUNT(*) FROM comentarios WHERE publicacion_id=p.id) AS puntos FROM publicaciones p ORDER BY puntos DESC,p.id DESC LIMIT 5'
    )
    return render_template(
        'feed.html',
        posts=posts,
        categoria=categoria,
        buscar=buscar,
        vista=vista,
        tendencias=tendencias,
    )


# Busca una publicación junto con los datos de su autor.
def obtener_post(id):
    post = consulta(
        'SELECT p.*,u.nombre,u.avatar,u.equipo FROM publicaciones p JOIN usuarios u ON p.usuario_id=u.id WHERE p.id=%s',
        (id,),
        'uno',
    )
    if not post:
        abort(404)
    return post


@app.route('/publicacion/<int:id>', methods=['GET', 'POST'])
@privado
# Muestra el debate y procesa los comentarios enviados.
def detalle(id):
    post = obtener_post(id)
    # Distingue la visualización del formulario de su envío.
    if request.method == 'POST':
        contenido = request.form.get('contenido', '').strip()
        if not 1 <= len(contenido) <= 1000:
            flash('Escribe un comentario de hasta 1000 caracteres.', 'error')
        else:
            # Identifica el comentario al que se responde, si existe.
            padre = request.form.get('respuesta_id', type=int)
            anterior = (
                consulta(
                    'SELECT * FROM comentarios WHERE id=%s AND publicacion_id=%s',
                    (padre, id),
                    'uno',
                )
                if padre
                else None
            )
            if padre and (not anterior or anterior['respuesta_id']):
                abort(400)
            consulta(
                'INSERT INTO comentarios(publicacion_id,usuario_id,contenido,respuesta_id) VALUES (%s,%s,%s,%s)',
                (id, session['uid'], contenido, padre),
                'escribir',
            )
            avisar(post['usuario_id'], id, 'ha comentado tu publicación')
            if anterior and anterior['usuario_id'] != post['usuario_id']:
                avisar(anterior['usuario_id'], id, 'ha respondido a tu comentario')
            return redirect(url_for('detalle', id=id) + '#comentarios')
    comentarios = consulta(
        'SELECT c.*,u.nombre,u.avatar,u.equipo,(SELECT COUNT(*) FROM likes_comentarios WHERE comentario_id=c.id) AS likes FROM comentarios c JOIN usuarios u ON c.usuario_id=u.id WHERE c.publicacion_id=%s ORDER BY c.fecha,c.id',
        (id,),
    )
    estado_post(post)
    post['likes'] = consulta(
        'SELECT COUNT(*) AS n FROM likes_publicaciones WHERE publicacion_id=%s',
        (id,),
        'uno',
    )['n']
    for c in comentarios:
        c['liked'] = bool(
            consulta(
                'SELECT 1 FROM likes_comentarios WHERE comentario_id=%s AND usuario_id=%s',
                (c['id'], session['uid']),
                'uno',
            )
        )
    # Busca si la publicación tiene una encuesta asociada.
    encuesta = consulta('SELECT * FROM encuestas WHERE publicacion_id=%s', (id,), 'uno')
    opciones = []
    voto = None
    if encuesta:
        opciones = consulta(
            'SELECT o.*, (SELECT COUNT(*) FROM votos WHERE opcion_id=o.id) AS total FROM opciones_encuesta o WHERE encuesta_id=%s',
            (encuesta['id'],),
        )
        voto = consulta(
            'SELECT opcion_id FROM votos WHERE encuesta_id=%s AND usuario_id=%s',
            (encuesta['id'], session['uid']),
            'uno',
        )
    return render_template(
        'detalle.html',
        post=post,
        comentarios=comentarios,
        encuesta=encuesta,
        opciones=opciones,
        voto=voto,
        total_votos=sum(o['total'] for o in opciones),
    )


@app.route('/nueva', methods=['GET', 'POST'])
@app.route('/editar/<int:id>', methods=['GET', 'POST'])
@privado
# Crea o modifica una publicación comprobando los permisos y los datos.
def editar(id=None):
    post = obtener_post(id) if id else None
    if post and post['usuario_id'] != session['uid']:
        abort(403)
    # Distingue la visualización del formulario de su envío.
    if request.method == 'POST':
        titulo = request.form.get('titulo', '').strip()
        contenido = request.form.get('contenido', '').strip()
        categoria = request.form.get('categoria', '')
        # Recoge las opciones no vacías del formulario.
        opciones = [x.strip() for x in request.form.getlist('opcion') if x.strip()]
        # Valida el número, longitud y variedad de las opciones.
        if opciones and (
            id
            or not 2 <= len(opciones) <= 5
            or len(set(opciones)) != len(opciones)
            or any(len(x) > 100 for x in opciones)
        ):
            flash('La encuesta necesita de 2 a 5 opciones distintas.', 'error')
            return render_template('editar.html', post=post)
        if (
            not 5 <= len(titulo) <= 120
            or not 10 <= len(contenido) <= 5000
            or categoria not in CATEGORIAS
        ):
            flash(
                'Revisa el título (5–120 caracteres), contenido (10–5000) y categoría.',
                'error',
            )
        else:
            if id:
                consulta(
                    'UPDATE publicaciones SET titulo=%s,contenido=%s,categoria=%s WHERE id=%s AND usuario_id=%s',
                    (titulo, contenido, categoria, id, session['uid']),
                    'escribir',
                )
            else:
                id = consulta(
                    'INSERT INTO publicaciones(titulo,contenido,categoria,usuario_id) VALUES (%s,%s,%s,%s)',
                    (titulo, contenido, categoria, session['uid']),
                    'escribir',
                )
            if opciones:
                e = consulta(
                    'INSERT INTO encuestas(publicacion_id) VALUES (%s)',
                    (id,),
                    'escribir',
                )
                for opcion in opciones:
                    consulta(
                        'INSERT INTO opciones_encuesta(encuesta_id,texto) VALUES (%s,%s)',
                        (e, opcion),
                        'escribir',
                    )
            flash('Publicación guardada.', 'ok')
            return redirect(url_for('detalle', id=id))
    return render_template('editar.html', post=post)


@app.post('/eliminar/<int:id>')
@privado
# Elimina una publicación si pertenece al usuario conectado.
def eliminar(id):
    if obtener_post(id)['usuario_id'] != session['uid']:
        abort(403)
    consulta(
        'DELETE FROM publicaciones WHERE id=%s AND usuario_id=%s',
        (id, session['uid']),
        'escribir',
    )
    flash('Publicación eliminada.', 'ok')
    return redirect(url_for('feed'))


@app.post('/comentario/<int:id>/eliminar')
@privado
# Elimina un comentario propio y desvincula sus respuestas.
def eliminar_comentario(id):
    comentario = consulta('SELECT * FROM comentarios WHERE id=%s', (id,), 'uno')
    if not comentario:
        abort(404)
    if comentario['usuario_id'] != session['uid']:
        abort(403)
    consulta(
        'UPDATE comentarios SET respuesta_id=NULL WHERE respuesta_id=%s',
        (id,),
        'escribir',
    )
    consulta(
        'DELETE FROM comentarios WHERE id=%s AND usuario_id=%s',
        (id, session['uid']),
        'escribir',
    )
    return redirect(
        url_for('detalle', id=comentario['publicacion_id']) + '#comentarios'
    )


# Recursos visuales: catálogo fijo, sin URLs introducidas por usuarios.
EQUIPOS = [
    '',
    'Real Madrid',
    'FC Barcelona',
    'Atlético de Madrid',
    'Real Betis',
    'Sevilla FC',
    'Valencia CF',
    'Athletic Club',
    'Otro',
]
AVATARES = ['verde', 'azul', 'rojo', 'dorado', 'morado']


# Comprueba si el usuario ha dado like o guardado la publicación.
def estado_post(p):
    for tabla, campo in [('likes_publicaciones', 'liked'), ('favoritos', 'saved')]:
        p[campo] = bool(
            consulta(
                f'SELECT 1 FROM {tabla} WHERE usuario_id=%s AND publicacion_id=%s',
                (session['uid'], p['id']),
                'uno',
            )
        )


# Crea una notificación para otro usuario, evitando avisos a uno mismo.
def avisar(usuario, id, texto):
    if usuario != session['uid']:
        consulta(
            'INSERT INTO notificaciones(usuario_id,publicacion_id,texto) VALUES (%s,%s,%s)',
            (usuario, id, session['nombre'] + ' ' + texto),
            'escribir',
        )


@app.post('/interaccion/<tipo>/<int:id>')
@privado
# Alterna likes y favoritos según exista o no el registro correspondiente.
def interaccion(tipo, id):
    # Limita las tablas y columnas a los tipos de interacción permitidos.
    tablas = {
        'like': ('likes_publicaciones', 'publicacion_id'),
        'guardar': ('favoritos', 'publicacion_id'),
        'comentario': ('likes_comentarios', 'comentario_id'),
    }
    if tipo not in tablas:
        abort(404)
    tabla, col = tablas[tipo]
    objeto = (
        consulta('SELECT * FROM comentarios WHERE id=%s', (id,), 'uno')
        if tipo == 'comentario'
        else obtener_post(id)
    )
    if not objeto:
        abort(404)
    post_id = objeto['publicacion_id'] if tipo == 'comentario' else id
    datos = (session['uid'], id)
    # Si la interacción ya existe, se elimina; si no, se crea.
    if consulta(
        f'SELECT 1 FROM {tabla} WHERE usuario_id=%s AND {col}=%s', datos, 'uno'
    ):
        consulta(
            f'DELETE FROM {tabla} WHERE usuario_id=%s AND {col}=%s', datos, 'escribir'
        )
    else:
        consulta(
            f'INSERT IGNORE INTO {tabla}(usuario_id,{col}) VALUES (%s,%s)',
            datos,
            'escribir',
        )
        if tipo != 'guardar':
            avisar(
                objeto['usuario_id'],
                post_id,
                'ha dado me gusta a tu '
                + ('comentario' if tipo == 'comentario' else 'publicación'),
            )
    return redirect(url_for('detalle', id=post_id))

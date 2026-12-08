# Datos ficticios para probar el foro sin tener que escribir todos los debates.

from app import consulta
from werkzeug.security import generate_password_hash

# Cuentas ficticias para probar el foro.
usuarios = [
    ('AlexFutbol', 'alex@demo.local', 'Real Madrid'),
    ('LauraGol', 'laura@demo.local', 'FC Barcelona'),
    ('Mario90', 'mario@demo.local', 'Atlético de Madrid')
]

ids = []

# Reutiliza los usuarios existentes para evitar duplicados.
for nombre, email, equipo in usuarios:
    u = consulta(
        'SELECT id FROM usuarios WHERE email=%s',
        (email,),
        'uno'
    )

    ids.append(
        u['id'] if u else consulta(
            'INSERT INTO usuarios(nombre,email,clave,equipo) VALUES (%s,%s,%s,%s)',
            (nombre, email, generate_password_hash('Futbol123'), equipo),
            'escribir'
        )
    )

# Debates de ejemplo repartidos entre los usuarios.
debates = [
    (
        '¿Qué hace a un equipo candidato al título?',
        'LaLiga',
        'Creo que la regularidad y la profundidad de plantilla son fundamentales. ¿Qué equipos os parecen más equilibrados?',
        0
    ),
    (
        '¿Presión alta o bloque bajo?',
        'Debate general',
        'Me interesa cómo cambia el planteamiento según el rival. ¿Preferís recuperar arriba o esperar y salir al contraataque?',
        1
    ),
    (
        'El valor de la cantera',
        'Fichajes',
        '¿Deberían los clubes apostar más por sus jóvenes antes de fichar jugadores de fuera?',
        2
    ),
    (
        'Las claves de una eliminatoria europea',
        'Champions League',
        'En las eliminatorias creo que gestionar los minutos finales es tan importante como marcar primero. ¿Qué opináis?',
        0
    ),
    (
        'Construir una selección competitiva',
        'Selecciones',
        '¿Elegiríais a los jugadores por su estado de forma o por su experiencia internacional?',
        1
    ),
    (
        '¿Qué sistema táctico preferís?',
        'Debate general',
        'El 4-3-3 permite ocupar bien las bandas, pero el 4-4-2 puede aportar equilibrio. ¿Cuál elegiríais?',
        2
    )
]

# Inserta cada debate solo si todavía no existe.
for titulo, cat, contenido, i in debates:
    if not consulta(
        'SELECT id FROM publicaciones WHERE titulo=%s AND usuario_id=%s',
        (titulo, ids[i]),
        'uno'
    ):
        p = consulta(
            'INSERT INTO publicaciones(titulo,categoria,contenido,usuario_id) VALUES (%s,%s,%s,%s)',
            (titulo, cat, contenido, ids[i]),
            'escribir'
        )

        consulta(
            'INSERT INTO comentarios(publicacion_id,usuario_id,contenido) VALUES (%s,%s,%s)',
            (p, ids[(i + 1) % 3], 'Interesante debate. Creo que también depende de los jugadores disponibles.'),
            'escribir'
        )

print('Datos de demostración preparados. alex@demo.local / Futbol123')

# Ejemplos adicionales de la versión 2; no se borran los datos existentes.
# Añade debates adicionales, algunos con encuestas.
for titulo, cat, contenido, i, opciones in [
    (
        '¿Messi o Cristiano: quién marcó más una época?',
        'Debate general',
        'Dos estilos muy distintos y una rivalidad histórica. ¿Con cuál os quedáis?',
        0,
        ['Messi', 'Cristiano', 'Los dos por igual']
    ),
    (
        '¿Qué pesa más en una final europea?',
        'Champions League',
        'La experiencia y la preparación táctica pueden marcar la diferencia.',
        1,
        ['Experiencia', 'Táctica', 'Estado de forma']
    ),
    (
        'El futuro de la cantera del Barça',
        'LaLiga',
        '¿Qué importancia debería tener la formación de jugadores jóvenes?',
        2,
        []
    ),
    (
        '¿Qué delantero necesita un gran equipo?',
        'Fichajes',
        'Me interesa comparar delanteros de área y jugadores que participan en la creación.',
        0,
        []
    ),
    (
        'El ambiente de las grandes noches',
        'Champions League',
        '¿Cuál es vuestro recuerdo favorito de una noche europea?',
        1,
        []
    )
]:
    p = consulta(
        'SELECT id FROM publicaciones WHERE titulo=%s AND usuario_id=%s',
        (titulo, ids[i]),
        'uno'
    )

    if p:
        continue

    pid = consulta(
        'INSERT INTO publicaciones(titulo,categoria,contenido,usuario_id) VALUES (%s,%s,%s,%s)',
        (titulo, cat, contenido, ids[i]),
        'escribir'
    )

    c = consulta(
        'INSERT INTO comentarios(publicacion_id,usuario_id,contenido) VALUES (%s,%s,%s)',
        (pid, ids[(i + 1) % 3], 'Para mí también cuenta mucho el contexto del equipo.'),
        'escribir'
    )

    consulta(
        'INSERT INTO comentarios(publicacion_id,usuario_id,contenido,respuesta_id) VALUES (%s,%s,%s,%s)',
        (pid, ids[(i + 2) % 3], 'Estoy de acuerdo, no todo se mide con números.', c),
        'escribir'
    )

    consulta(
        'INSERT IGNORE INTO likes_publicaciones VALUES (%s,%s)',
        (ids[(i + 1) % 3], pid),
        'escribir'
    )

    consulta(
        'INSERT IGNORE INTO likes_comentarios VALUES (%s,%s)',
        (ids[i], c),
        'escribir'
    )

    consulta(
        'INSERT IGNORE INTO favoritos VALUES (%s,%s)',
        (ids[(i + 2) % 3], pid),
        'escribir'
    )

    if opciones:
        e = consulta(
            'INSERT INTO encuestas(publicacion_id) VALUES (%s)',
            (pid,),
            'escribir'
        )

        for j, o in enumerate(opciones):
            oid = consulta(
                'INSERT INTO opciones_encuesta(encuesta_id,texto) VALUES (%s,%s)',
                (e, o),
                'escribir'
            )

            if j < 2:
                consulta(
                    'INSERT IGNORE INTO votos VALUES (%s,%s,%s)',
                    (ids[(i + j + 1) % 3], e, oid),
                    'escribir'
                )

    consulta(
        'INSERT INTO notificaciones(usuario_id,publicacion_id,texto) VALUES (%s,%s,%s)',
        (ids[i], pid, 'Un usuario ha comentado tu debate de ejemplo'),
        'escribir'
    )

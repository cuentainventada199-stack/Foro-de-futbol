USE footballtalk;
-- Añade los campos de personalización sin borrar las cuentas existentes.
ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS bio VARCHAR(300) NOT NULL DEFAULT '', ADD COLUMN IF NOT EXISTS avatar VARCHAR(20) NOT NULL DEFAULT 'verde';
-- Permite identificar el comentario al que responde otro comentario.
ALTER TABLE comentarios ADD COLUMN IF NOT EXISTS respuesta_id INT NULL;
-- La clave primaria compuesta impide duplicar likes de un usuario en un debate.
CREATE TABLE IF NOT EXISTS likes_publicaciones (usuario_id INT NOT NULL, publicacion_id INT NOT NULL, PRIMARY KEY(usuario_id,publicacion_id), FOREIGN KEY(usuario_id) REFERENCES usuarios(id), FOREIGN KEY(publicacion_id) REFERENCES publicaciones(id) ON DELETE CASCADE);
-- Registra los likes de cada usuario en los comentarios.
CREATE TABLE IF NOT EXISTS likes_comentarios (usuario_id INT NOT NULL, comentario_id INT NOT NULL, PRIMARY KEY(usuario_id,comentario_id), FOREIGN KEY(usuario_id) REFERENCES usuarios(id), FOREIGN KEY(comentario_id) REFERENCES comentarios(id) ON DELETE CASCADE);
-- Relaciona usuarios con las publicaciones que guardan.
CREATE TABLE IF NOT EXISTS favoritos (usuario_id INT NOT NULL, publicacion_id INT NOT NULL, PRIMARY KEY(usuario_id,publicacion_id), FOREIGN KEY(usuario_id) REFERENCES usuarios(id), FOREIGN KEY(publicacion_id) REFERENCES publicaciones(id) ON DELETE CASCADE);
-- Permite asociar una encuesta a cada publicación.
CREATE TABLE IF NOT EXISTS encuestas (id INT AUTO_INCREMENT PRIMARY KEY, publicacion_id INT NOT NULL UNIQUE, FOREIGN KEY(publicacion_id) REFERENCES publicaciones(id) ON DELETE CASCADE);
-- Guarda las posibles respuestas de cada encuesta.
CREATE TABLE IF NOT EXISTS opciones_encuesta (id INT AUTO_INCREMENT PRIMARY KEY, encuesta_id INT NOT NULL, texto VARCHAR(100) NOT NULL, FOREIGN KEY(encuesta_id) REFERENCES encuestas(id) ON DELETE CASCADE);
-- La clave primaria compuesta limita a un voto por usuario y encuesta.
CREATE TABLE IF NOT EXISTS votos (usuario_id INT NOT NULL, encuesta_id INT NOT NULL, opcion_id INT NOT NULL, PRIMARY KEY(usuario_id,encuesta_id), FOREIGN KEY(usuario_id) REFERENCES usuarios(id), FOREIGN KEY(encuesta_id) REFERENCES encuestas(id) ON DELETE CASCADE, FOREIGN KEY(opcion_id) REFERENCES opciones_encuesta(id) ON DELETE CASCADE);
-- Guarda los avisos y su estado de lectura.
CREATE TABLE IF NOT EXISTS notificaciones (id INT AUTO_INCREMENT PRIMARY KEY, usuario_id INT NOT NULL, publicacion_id INT NOT NULL, texto VARCHAR(160) NOT NULL, leida BOOLEAN DEFAULT FALSE, fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(usuario_id) REFERENCES usuarios(id), FOREIGN KEY(publicacion_id) REFERENCES publicaciones(id) ON DELETE CASCADE);

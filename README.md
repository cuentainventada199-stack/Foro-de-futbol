# FootballTalk

Foro de fútbol con Flask, Jinja2 y MariaDB. Interfaz propia sin dependencias externas.

## Instalación en Windows

1. Inicia Apache y MySQL en XAMPP.
2. Abre http://localhost/phpmyadmin e importa `footballtalk.sql` desde Importar.
3. Abre esta carpeta en VS Code y ejecuta en PowerShell:

```powershell
py -m pip install -r requirements.txt
py demo.py
py app.py
```

4. Abre http://127.0.0.1:5000.

El paso `demo.py` es opcional: añade usuarios y debates ficticios. Cuenta de prueba: alex@demo.local / Futbol123 (también laura@demo.local y mario@demo.local con la misma contraseña).

Por defecto se conecta a 127.0.0.1:3306 con root sin contraseña. Si tu instalación es distinta, antes de ejecutar `demo.py` y `app.py` configura `$env:DB_PASSWORD="tu contraseña"` o `$env:DB_PORT="3307"` según corresponda. También admite DB_USER y DB_HOST. No publiques credenciales reales.

## Estructura

- app.py: rutas, validación, sesiones y consultas parametrizadas.
- templates/: plantillas Jinja2 propias.
- static/: CSS propio.
- footballtalk.sql: creación de tablas y relaciones.
- demo.py: datos ficticios opcionales para pruebas locales.

## Demo

Registrar una cuenta, entrar, filtrar, crear un debate, comentar desde otra cuenta, editar el debate con su autor, cambiar contraseña, cerrar sesión y volver a entrar. Comprobar las tablas en phpMyAdmin. Eliminar una publicación de prueba y comprobar que desaparecen sus comentarios.

Aplicación pensada para desarrollo local, no para despliegue público. No utilizar cuentas de demostración en producción. La clave de sesión se genera al arrancar salvo que se configure SECRET_KEY; al reiniciar se cerrarán las sesiones anteriores.

## Versión 2

Con MySQL iniciado, importar `actualizar.sql` si ya existe la base de datos. Para una instalación nueva importar `footballtalk.sql`. No borrar la base de datos anterior. Realizar una copia de seguridad antes.

Ejecutar:

```powershell
py -m pip install -r requirements.txt
py demo.py
py app.py
```

Los avatares son iniciales de colores. El campo de fútbol está dibujado con CSS. Si ya usabas la versión 2, no necesitas actualizar la base de datos: la antigua columna imagen puede permanecer sin uso.

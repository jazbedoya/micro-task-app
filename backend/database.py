from flask_sqlalchemy import SQLAlchemy

#configuramos la conexion a SQlite,solo se hace una vez y los demas arhivos los importn cuando necesitan

db= SQLAlchemy()

#db es el objeto principal de SQLAlchemy, por ahora esta vacio- lo conectamos a Flask
#en app.py con db.init_app(app)
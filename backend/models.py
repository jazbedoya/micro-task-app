from database import db
from werkzeug.security import generate_password_hash, check_password_hash


class User(db.Model):
    __tablename__= "users"

    id= db.Column(db.Integer,primary_key=True)
    email = db.Column(db.String(200),nullable=False,unique=True,)
    password_hash= db.Column (db.String(200), nullable=False)

    tasks = db.relationship("Task", backref="owner", lazy=True)

    #nunca guardamos la contraseña real, generate_password_hash("mi_password")
    #cada vez que lo llamamos genera un hash distinto
    
    def set_password(self, password):
        self.password_hash= generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


    def to_dict(self):
        return{
            "id" : self.id,
           "email": self.email,
        }







class Task(db.Model):
    #al heredar de base, SQLAlchemy genera automaticamente: CREATE TABLE tasks(id , title, completed)

    __tablename__= "tasks" #nombre de la tabla en sql

    id= db.Column(
       db.Integer,
        primary_key=True,
        index=True,
    )

    title=db.Column(
        db.String(200),
        nullable=False, #este campo es obligatorio no puede ser null
    )

    completed=db.Column(
        db.Boolean,
        default=False,
        nullable=False,
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False,
    )

    def to_dict(self):
        #Convierte el objeto python en un diccionario, flask neceista diccionario para convertilos Json con jsonify().
        #con este metodo solo escribo tasks.to_dict(), y la convierto a diccionario 

        return{
            "id": self.id,
            "title": self.title,
            "completed": self.completed,
        }
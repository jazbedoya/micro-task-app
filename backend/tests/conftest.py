import pytest
from app import app as flask_app
from database import db as _db


#fixture funcione que prepara el entorno para cada test y lo limpia despues
@pytest.fixture
def app():   #Crea una version de mi app configuarada para testing
    flask_app.config.update({
        "TESTING": True, #activa el modo test de flask
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:", #crea una base de datos en memoria
        "JWT_SECRET_KEY": "clave-secreta-para-tests",
    })

    #creamos todas las tablas en la db de prueba
    with flask_app.app_context():
        _db.create_all()
        yield flask_app  #entregamos la app al test
        _db.drop_all()  #borramos todo al terminar



#Cliente de prueba simula peticion HTTP, es como postman pero en codigo python
@pytest.fixture
def client(app):
    return app.test_client()


#registra un usuario . hace login y devuelve el token JWT
@pytest.fixture
def auth_headers(client):

    #Registrar un usuario de prueba 
    client.post("/auth/register", json={
        "email":"test@mail.com",
        "password":"123456"
    })

    #Hacer login y obtener token
    response = client.post("/auth/login",json={
        "email":"test@mail.com",
        "password": "123456"
    })

    token = response.get_json()["token"]

    #devolvemos el headers listo para usar en cada request
    return {"Authorization":f"Bearer {token}"}
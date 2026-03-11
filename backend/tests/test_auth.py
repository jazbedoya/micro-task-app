#Probamos todas las rutas de autemticacion:


#Registro
def test_registro_exitoso(client):
    #si todo sale bien, mandamos email y password validos
    response= client.post("/auth/register", json={
        "email": "jazmin@gmail.com",
        "password": "123456"
    })
    data = response.get_json()

    #assert = esto debe ser verdad, si no el test falla y deja un mensaje claro

    assert response.status_code == 201
    assert data["message"]== "Usuario creado"
    assert data["user"]["email"]== "jazmin@gmail.com"


    #la contraseña mumca debe aparecer en la respuesta
    assert "password" not in data ["user"]
    assert "password_hash" not in data ["user"]


#intentamos registrar el email 2 veces la segunda debe fallar
def test_registro_email_duplicado(client):
    client.post("/auth/register", json={
        "email":"jaz@gmail.com",
        "password":"123456"
    })

    #registro con el segundo email debe fallar
    response=client.post("/auth/register", json={
        "email": "jaz@gmail.com",
        "password":"otrapassword"
    })

    assert response.status_code == 409
    assert "error" in response.get_json()

#regsitro sin email
def test_registro_sin_email(client):
    response = client.post("/auth/register", json={
        "password": "123456"
    })
    assert response.status_code== 400

#regsitro sin password
def test_registro_sin_password(client):
    response = client.post("/auth/register", json={
        "email": "jazbedoya@gamil.com"
    })
    assert response.status_code== 400

#regsitro body vacio
def test_registro_body_vacio(client):
    response = client.post("/auth/register", json={})
    assert response.status_code== 400


#LOGIN

def test_login_exitoso(client):
    #Primero registramos al usuario
    client.post("/auth/register", json={
        "email": "jazmin@gmail.com",
        "password": "123456"
    })

    #Luego hacemos login
    response = client.post("/auth/login", json={
        "email": "jazmin@gmail.com",
        "password": "123456"
    })

    data = response.get_json()
    assert response.status_code == 200

    #el token debe existir y ser un string
    assert "token" in data
    assert isinstance(data["token"],str)
    assert len(data["token"])>0

    # los datos del usuario debe estar presentes
    assert data ["user"]["email"]== "jazmin@gmail.com"


def test_login_password_incorrecto(client):
    client.post("/auth/register", json={
        "email": "jazmin@gmail.com",
        "password": "123456"
    })

    response= client.post("/auth/login", json={
         "email": "jazmin@gmail.com",
        "password": "password_incorrecta"
    })

    assert response.status_code== 401
    assert "error" in response.get_json()

def test_login_usuario_inexistente(client):
    response = client.post("/auth/login", json={
        "email": "noexiste@mail.com",
        "password": "123456"
    })
    assert response.status_code == 401

def test_login_sin_datos(client):
    response = client.post("/auth/login", json={})
    assert response.status_code == 400

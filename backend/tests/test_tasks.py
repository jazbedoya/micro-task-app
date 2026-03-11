# tests/test_tasks.py
# ─────────────────────────────────────────────────────────────
# Probamos todas las rutas de tareas:
#   ✅ Crear tarea
#   ✅ Listar tareas
#   ✅ Obtener una tarea
#   ✅ Editar tarea
#   ✅ Eliminar tarea
#   ✅ Toggle completada
#   ✅ Rutas sin token → 401
#   ✅ Acceder a tarea de otro usuario → 403
# ─────────────────────────────────────────────────────────────


#  CREAR TAREA


def test_crear_tarea(client, auth_headers):
    """
    auth_headers viene del conftest.py —
    ya tiene el token del usuario de prueba.
    """
    response = client.post("/tasks", json={
        "title": "Aprender pytest"
    }, headers=auth_headers)

    data = response.get_json()

    assert response.status_code == 201
    assert data["title"] == "Aprender pytest"
    assert data["completed"] is False
    assert "id" in data


def test_crear_tarea_sin_titulo(client, auth_headers):
    """
    Intentamos crear una tarea sin título.
    Debe fallar con 400.
    """
    response = client.post("/tasks", json={}, headers=auth_headers)
    assert response.status_code == 400


def test_crear_tarea_titulo_vacio(client, auth_headers):
    """
    Título con solo espacios — equivale a vacío.
    Debe fallar con 400.
    """
    response = client.post("/tasks", json={
        "title": "   "
    }, headers=auth_headers)

    assert response.status_code == 400


def test_crear_tarea_sin_token(client):
    """
    Sin token JWT la ruta debe devolver 401.
    @jwt_required() lo hace automáticamente.
    """
    response = client.post("/tasks", json={
        "title": "Tarea sin token"
    })

    assert response.status_code == 401



#  LISTAR TAREAS


def test_listar_tareas_vacio(client, auth_headers):
    """
    Usuario nuevo sin tareas.
    Debe devolver lista vacía, no un error.
    """
    response = client.get("/tasks", headers=auth_headers)

    assert response.status_code == 200
    assert response.get_json() == []


def test_listar_tareas(client, auth_headers):
    """
    Creamos 2 tareas y verificamos que aparecen las dos.
    """
    client.post("/tasks", json={"title": "Tarea 1"}, headers=auth_headers)
    client.post("/tasks", json={"title": "Tarea 2"}, headers=auth_headers)

    response = client.get("/tasks", headers=auth_headers)
    data = response.get_json()

    assert response.status_code == 200
    assert len(data) == 2


def test_listar_solo_mis_tareas(client, app):
    """
    Verificamos que cada usuario solo ve SUS tareas.
    Creamos dos usuarios con tareas distintas.
    """
    # Usuario 1
    client.post("/auth/register", json={
        "email": "usuario1@mail.com",
        "password": "123456"
    })
    login1 = client.post("/auth/login", json={
        "email": "usuario1@mail.com",
        "password": "123456"
    })
    headers1 = {"Authorization": f"Bearer {login1.get_json()['token']}"}

    # Usuario 2
    client.post("/auth/register", json={
        "email": "usuario2@mail.com",
        "password": "123456"
    })
    login2 = client.post("/auth/login", json={
        "email": "usuario2@mail.com",
        "password": "123456"
    })
    headers2 = {"Authorization": f"Bearer {login2.get_json()['token']}"}

    # Usuario 1 crea 2 tareas
    client.post("/tasks", json={"title": "Tarea de usuario 1"}, headers=headers1)
    client.post("/tasks", json={"title": "Otra tarea de usuario 1"}, headers=headers1)

    # Usuario 2 crea 1 tarea
    client.post("/tasks", json={"title": "Tarea de usuario 2"}, headers=headers2)

    # Cada usuario solo ve las suyas
    tareas_user1 = client.get("/tasks", headers=headers1).get_json()
    tareas_user2 = client.get("/tasks", headers=headers2).get_json()

    assert len(tareas_user1) == 2
    assert len(tareas_user2) == 1


#  EDITAR TAREA
def test_editar_tarea(client, auth_headers):
    """
    Creamos una tarea y la editamos.
    Verificamos que el título cambió.
    """
    # Crear
    crear = client.post("/tasks", json={
        "title": "Título original"
    }, headers=auth_headers)
    task_id = crear.get_json()["id"]

    # Editar
    response = client.put(f"/tasks/{task_id}", json={
        "title": "Título actualizado"
    }, headers=auth_headers)

    data = response.get_json()

    assert response.status_code == 200
    assert data["title"] == "Título actualizado"


def test_editar_tarea_inexistente(client, auth_headers):
    """
    Intentamos editar una tarea que no existe.
    Debe devolver 404.
    """
    response = client.put("/tasks/9999", json={
        "title": "No existe"
    }, headers=auth_headers)

    assert response.status_code == 404


#  ELIMINAR TAREA


def test_eliminar_tarea(client, auth_headers):
    """
    Creamos una tarea, la eliminamos y verificamos
    que ya no aparece en la lista.
    """
    # Crear
    crear = client.post("/tasks", json={
        "title": "Tarea a eliminar"
    }, headers=auth_headers)
    task_id = crear.get_json()["id"]

    # Eliminar
    response = client.delete(f"/tasks/{task_id}", headers=auth_headers)
    assert response.status_code == 200

    # Verificar que ya no existe
    tareas = client.get("/tasks", headers=auth_headers).get_json()
    ids = [t["id"] for t in tareas]
    assert task_id not in ids


def test_eliminar_tarea_de_otro_usuario(client, app):
    """
    Un usuario NO puede eliminar tareas de otro.
    Debe devolver 403 Forbidden.
    """
    # Usuario 1 crea una tarea
    client.post("/auth/register", json={
        "email": "usuario1@mail.com",
        "password": "123456"
    })
    login1 = client.post("/auth/login", json={
        "email": "usuario1@mail.com",
        "password": "123456"
    })
    headers1 = {"Authorization": f"Bearer {login1.get_json()['token']}"}

    crear = client.post("/tasks", json={
        "title": "Tarea privada"
    }, headers=headers1)
    task_id = crear.get_json()["id"]

    # Usuario 2 intenta eliminarla
    client.post("/auth/register", json={
        "email": "usuario2@mail.com",
        "password": "123456"
    })
    login2 = client.post("/auth/login", json={
        "email": "usuario2@mail.com",
        "password": "123456"
    })
    headers2 = {"Authorization": f"Bearer {login2.get_json()['token']}"}

    response = client.delete(f"/tasks/{task_id}", headers=headers2)
    assert response.status_code == 403


#  TOGGLE COMPLETADA


def test_toggle_tarea(client, auth_headers):

    # Crear tarea (completed=False por defecto)
    crear = client.post("/tasks", json={
        "title": "Tarea para toggle"
    }, headers=auth_headers)
    task_id = crear.get_json()["id"]

    # Primer toggle → debe ser True
    response1 = client.post(f"/tasks/{task_id}/toggle", headers=auth_headers)
    assert response1.get_json()["completed"] is True

    # Segundo toggle → debe volver a False
    response2 = client.post(f"/tasks/{task_id}/toggle", headers=auth_headers)
    assert response2.get_json()["completed"] is False
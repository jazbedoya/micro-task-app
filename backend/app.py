import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, jwt_required, get_jwt_identity
from database import db
from models import Task, User
from auth import auth_bp
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

# ── Inicializar ────────────────────────────────
db.init_app(app)
JWTManager(app)
CORS(app, resources={r"/*": {"origins": os.getenv("CORS_ORIGINS", "*")}})

# ── Registrar rutas de autenticacion ──────────
app.register_blueprint(auth_bp, url_prefix="/auth")

# ── Crear tablas ───────────────────────────────
with app.app_context():
    db.create_all()


# ─────────────────────────────────────────────
# GET /health — health check para Kubernetes
# ─────────────────────────────────────────────
@app.route("/health", methods=["GET"])
def health_check():
    try:
        db.session.execute(db.text("SELECT 1"))
        return jsonify({"status": "healthy"}), 200
    except Exception as e:
        return jsonify({"status": "unhealthy", "error": str(e)}), 503


# ─────────────────────────────────────────────
# GET /tasks — listar mis tareas
# ─────────────────────────────────────────────
@app.route("/tasks", methods=["GET"])
@jwt_required()
def get_tasks():
    current_user_id = int(get_jwt_identity())
    tasks = Task.query.filter_by(user_id=current_user_id).all()
    return jsonify([task.to_dict() for task in tasks])


# ─────────────────────────────────────────────
# POST /tasks — crear una tarea
# ─────────────────────────────────────────────
@app.route("/tasks", methods=["POST"])
@jwt_required()
def create_task():
    current_user_id = int(get_jwt_identity())
    data = request.get_json()

    if not data or not data.get("title", "").strip():
        return jsonify({"error": "El titulo es obligatorio"}), 400

    task = Task(
        title=data["title"].strip(),
        completed=False,
        user_id=current_user_id,
    )

    db.session.add(task)
    db.session.commit()
    return jsonify(task.to_dict()), 201


# ─────────────────────────────────────────────
# GET /tasks/<id> — obtener una tarea
# ─────────────────────────────────────────────
@app.route("/tasks/<int:task_id>", methods=["GET"])
@jwt_required()
def get_task(task_id):
    current_user_id = int(get_jwt_identity())
    task = db.get_or_404(Task, task_id)

    if task.user_id != current_user_id:
        return jsonify({"error": "No tienes permiso"}), 403

    return jsonify(task.to_dict())


# ─────────────────────────────────────────────
# PUT /tasks/<id> — editar una tarea
# ─────────────────────────────────────────────
@app.route("/tasks/<int:task_id>", methods=["PUT"])
@jwt_required()
def update_task(task_id):
    current_user_id = int(get_jwt_identity())
    task = db.get_or_404(Task, task_id)

    if task.user_id != current_user_id:
        return jsonify({"error": "No tienes permiso"}), 403

    data = request.get_json()
    if not data:
        return jsonify({"error": "No se enviaron datos"}), 400

    if "title" in data:
        if not data["title"].strip():
            return jsonify({"error": "El titulo no puede estar vacio"}), 400
        task.title = data["title"].strip()

    if "completed" in data:
        task.completed = data["completed"]

    db.session.commit()
    return jsonify(task.to_dict())


# ─────────────────────────────────────────────
# DELETE /tasks/<id> — eliminar una tarea
# ─────────────────────────────────────────────
@app.route("/tasks/<int:task_id>", methods=["DELETE"])
@jwt_required()
def delete_task(task_id):
    current_user_id = int(get_jwt_identity())
    task = db.get_or_404(Task, task_id)

    if task.user_id != current_user_id:
        return jsonify({"error": "No tienes permiso"}), 403

    db.session.delete(task)
    db.session.commit()
    return jsonify({"message": f"Tarea {task_id} eliminada"})


# ─────────────────────────────────────────────
# POST /tasks/<id>/toggle — cambiar estado
# ─────────────────────────────────────────────
@app.route("/tasks/<int:task_id>/toggle", methods=["POST"])
@jwt_required()
def toggle_task(task_id):
    current_user_id = int(get_jwt_identity())
    task = db.get_or_404(Task, task_id)

    if task.user_id != current_user_id:
        return jsonify({"error": "No tienes permiso"}), 403

    task.completed = not task.completed
    db.session.commit()
    return jsonify(task.to_dict())


if __name__ == "__main__":
    app.run(debug=True, port=5000)

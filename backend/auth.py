from flask import request, jsonify, Blueprint
from flask_jwt_extended import create_access_token
from models import User
from database import db



auth_bp= Blueprint("auth",__name__)

@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json() 
    #validacion de los campos obligatorios

    if not data or not data.get("email") or not data.get("password"):
        return jsonify({"error": "Los datos son requeridos"}),400
    
    email = data["email"].lower().strip()
    password = data ["password"]


    #Verificar que el email ya no este regsitrado
    if User.query.filter_by(email=email).first():
        return jsonify({"error": "el email ya esta registrado"}),409
    
    #Crear usuario y hashear contraseña con set_password()
    user = User(email= email)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()


    return jsonify({"message": "Usuario creado", "user": user.to_dict()}),201


@auth_bp.route("/login", methods=["POST"])
def login ():
    data= request.get_json()

    if not data or not data.get("email") or not data.get("password"):
        return jsonify({"error": "Los datos son requeridos"}), 400

    email = data["email"].lower().strip()
    password= data["password"]


    #filtar por email
    user = User.query.filter_by(email= email). first()

    if not user or not user.check_password(password):
        return jsonify({"error": "Credenciales invalidas"}),401
    

    #Crea token con la identidad del usuario
    token = create_access_token(identity=str(user.id))


    return jsonify({
        "token":token,
        "user":user.to_dict()
    })

    



    

    

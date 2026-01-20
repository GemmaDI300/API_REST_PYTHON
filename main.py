# main.py
from fastapi import FastAPI, Depends, HTTPException, status
from typing import List
from datetime import date
import os
from dotenv import load_dotenv

from database import get_db_connection
from schemas import UsuarioCreate, UsuarioResponse, UsuarioUpdate, LoginRequest
from models import hash_password
from auth import authenticate_user, create_access_token, get_current_user

load_dotenv()

app = FastAPI(
    title="API de Gestión de Usuarios",
)

# Endpoint para login
@app.post("/login")
def login(credentials: LoginRequest):
    user = authenticate_user(credentials.usuario, credentials.contraseña)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos",
        )
    access_token = create_access_token(data={"sub": user["usuario"]})
    return {"access_token": access_token, "token_type": "bearer"}

# Endpoints protegidos
@app.post("/usuarios/", response_model=UsuarioResponse, status_code=status.HTTP_201_CREATED)
def crear_usuario(usuario: UsuarioCreate, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()

    # Verificar duplicados
    cursor.execute("SELECT * FROM usuarios WHERE usuario = %s OR email = %s", 
                   (usuario.usuario, usuario.email))
    if cursor.fetchone():
        conn.close()
        raise HTTPException(status_code=400, detail="Usuario o email ya existen")

    hashed_pw = hash_password(usuario.contraseña)
    query = """
        INSERT INTO usuarios (nombre, apellido, edad, sexo, fecha_nacimiento, 
        direccion, telefono, email, usuario, contraseña)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    values = (
        usuario.nombre, usuario.apellido, usuario.edad, usuario.sexo,
        usuario.fecha_nacimiento, usuario.direccion, usuario.telefono,
        usuario.email, usuario.usuario, hashed_pw
    )
    cursor.execute(query, values)
    conn.commit()
    usuario_id = cursor.lastrowid
    conn.close()
    return {**usuario.dict(), "id": usuario_id}

@app.get("/usuarios/", response_model=List[UsuarioResponse])
def listar_usuarios(current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, nombre, apellido, edad, sexo, fecha_nacimiento, "
                   "direccion, telefono, email, usuario FROM usuarios")
    usuarios = cursor.fetchall()
    conn.close()
    return usuarios

@app.get("/usuarios/{usuario_id}", response_model=UsuarioResponse)
def obtener_usuario(usuario_id: int, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id, nombre, apellido, edad, sexo, fecha_nacimiento, "
                   "direccion, telefono, email, usuario FROM usuarios WHERE id = %s", (usuario_id,))
    usuario = cursor.fetchone()
    conn.close()
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return usuario

@app.put("/usuarios/{usuario_id}", response_model=UsuarioResponse)
def actualizar_usuario(usuario_id: int, datos: UsuarioUpdate, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # Obtener usuario actual
    cursor.execute("SELECT * FROM usuarios WHERE id = %s", (usuario_id,))
    existing = cursor.fetchone()
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    update_fields = []
    values = []

    for field, value in datos.dict(exclude_unset=True).items():
        if value is not None:
            if field == "contraseña":
                value = hash_password(value)
            update_fields.append(f"{field} = %s")
            values.append(value)

    if not update_fields:
        conn.close()
        return existing

    values.append(usuario_id)
    query = f"UPDATE usuarios SET {', '.join(update_fields)} WHERE id = %s"
    cursor.execute(query, values)
    conn.commit()
    conn.close()

    # Devolver usuario actualizado
    conn2 = get_db_connection()
    cur2 = conn2.cursor(dictionary=True)
    cur2.execute("SELECT id, nombre, apellido, edad, sexo, fecha_nacimiento, "
                 "direccion, telefono, email, usuario FROM usuarios WHERE id = %s", (usuario_id,))
    updated = cur2.fetchone()
    conn2.close()
    return updated

@app.delete("/usuarios/{usuario_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_usuario(usuario_id: int, current_user: dict = Depends(get_current_user)):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM usuarios WHERE id = %s", (usuario_id,))
    if cursor.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    conn.commit()
    conn.close()
    return
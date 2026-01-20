# schemas.py
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import date

class LoginRequest(BaseModel):
    usuario: str
    contraseña: str

class UsuarioBase(BaseModel):
    nombre: str
    apellido: str
    edad: int
    sexo: str  # 'M' o 'F'
    fecha_nacimiento: date
    direccion: Optional[str] = None
    telefono: Optional[str] = None
    email: EmailStr
    usuario: str

class UsuarioCreate(UsuarioBase):
    contraseña: str

class UsuarioUpdate(BaseModel):
    nombre: Optional[str] = None
    apellido: Optional[str] = None
    edad: Optional[int] = None
    sexo: Optional[str] = None
    fecha_nacimiento: Optional[date] = None
    direccion: Optional[str] = None
    telefono: Optional[str] = None
    email: Optional[EmailStr] = None
    usuario: Optional[str] = None
    contraseña: Optional[str] = None

class UsuarioResponse(UsuarioBase):
    id: int

    class Config:
        from_attributes = True  # Para compatibilidad si usas ORM más adelante
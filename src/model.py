import os
from pathlib import Path
from typing import Optional

import mysql.connector
from mysql.connector.abstracts import MySQLCursorAbstract
from dotenv import load_dotenv
from pydantic import BaseModel, EmailStr, Field

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

HOST = os.getenv("DB_HOST")
PORT = os.getenv("DB_PORT")
USER = os.getenv("DB_USER")
PASSWORD = os.getenv("DB_PASSWORD")
DATABASE = os.getenv("DB_NAME")

class User(BaseModel):
    nom: Optional[str] = Field(default=None, max_length=20)
    prenom: Optional[str] = Field(default=None, max_length=20)
    sexe: Optional[str] = Field(default=None)
    email: EmailStr = Field()
    password: str = Field(min_length=8)

def forward_db_user(cursor: MySQLCursorAbstract, conn: mysql.connector.MySQLConnection, data: User, password_hash: str) -> None:
    cursor.execute(
        """
        INSERT INTO users (email, password_hash, nom, prenom, sexe)
        VALUES (%s, %s, %s, %s, %s)
        """,
        (data.email, password_hash, data.nom, data.prenom, data.sexe),
    )
    conn.commit()

def get_connection():
    return mysql.connector.connect(
        host=HOST,
        port=PORT,
        user=USER,
        password=PASSWORD,
        database=DATABASE,
    )
def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            email VARCHAR(255) NOT NULL UNIQUE,
            password_hash VARCHAR(255) NOT NULL,
            nom VARCHAR(20),
            prenom VARCHAR(20),
            sexe VARCHAR(20)
        )
    """)
    conn.commit()
    cursor.close()
    conn.close()

def user_already_exists(cursor, email: str) -> bool:
    cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
    return cursor.fetchone() is not None


def get_user_by_email(cursor, email: str):
    cursor.execute(
        "SELECT id, email, password_hash, nom, prenom, sexe FROM users WHERE email = %s",
        (email,),
    )
    return cursor.fetchone()

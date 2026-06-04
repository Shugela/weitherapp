import json
import os
from pathlib import Path
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse
from typing import Annotated
from urllib.parse import urlencode
from urllib.request import urlopen

import uvicorn
from dotenv import load_dotenv

try:
    from src.model import User, init_db, get_connection, user_already_exists, forward_db_user, get_user_by_email
    from src.auth import password_hash, encode_jwt, verify_password
except ModuleNotFoundError:
    from model import User, init_db, get_connection, user_already_exists, forward_db_user, get_user_by_email
    from auth import password_hash, encode_jwt, verify_password

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

app = FastAPI()
init_db()

templates = Jinja2Templates(directory="templates")


def fetch_json(url: str):
    with urlopen(url, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))

@app.get("/")
def read_root():
    return RedirectResponse("/users")

# Inscription
@app.get("/users")
def inscription(request: Request):
    return templates.TemplateResponse(request=request, name="inscription.html", context={"request": request})

@app.post("/users")
async def from_inscription(data: Annotated[User, Form()]):

    # Vérification si email ou mdp sont vides
    if not data.email or not data.password:
        raise HTTPException(status_code=400, detail="Email and password are required.")
    
    if data.email and "@" not in data.email:
        raise HTTPException(status_code=400, detail="Invalid email format.")

    # Vérification métier
    if len(data.password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters long.")
    
    if data.nom and len(data.nom) > 20:
        raise HTTPException(status_code=400, detail="Nom must be at most 20 characters long.")
    
    if data.prenom and len(data.prenom) > 20:
        raise HTTPException(status_code=400, detail="Prenom must be at most 20 characters long.")
    
    if data.sexe not in ["masculin", "feminin", "autre"]:
        raise HTTPException(status_code=400, detail="Invalid sexe.")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    # check si l'email existe déjà dans la base de données
    if user_already_exists(cursor, data.email):
        cursor.close()
        conn.close()
        raise HTTPException(status_code=400, detail="Email already exists")
    
    # Hashage du mot de passe
    hashed_password = password_hash(data.password)

    # Insertion de l'utilisateur dans la base de données
    forward_db_user(cursor, conn, data, hashed_password)

    user_id = cursor.lastrowid
    cursor.close()
    conn.close()

    # token JWT
    if user_id is None:
        raise HTTPException(status_code=500, detail="Failed to create user.")
    
    response = RedirectResponse(url="/plan", status_code=303)
    token = encode_jwt(int(user_id))
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,  # passer en True en production (HTTPS)
    )
    return response

# Login
@app.get("/login")
def login(request: Request):
    return templates.TemplateResponse(request=request, name="login.html", context={"request": request})

@app.post("/login")
async def from_login(data: Annotated[User, Form()]):

    # Vérification si email ou mdp sont vides
    if not data.email or not data.password:
        raise HTTPException(status_code=400, detail="Email and password are required.")

    if data.email and "@" not in data.email:
        raise HTTPException(status_code=400, detail="Invalid email format.")

    if len(data.password) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters long.")

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    # Récupération de l'utilisateur par email
    user = get_user_by_email(cursor, data.email)
    if user is None:
        cursor.close()
        conn.close()
        raise HTTPException(status_code=400, detail="Invalid email or password.")

    # Vérification du mot de passe
    if not verify_password(data.password, user["password_hash"]):
        cursor.close()
        conn.close()
        raise HTTPException(status_code=400, detail="Invalid email or password.")

    cursor.close()
    conn.close()

    # token JWT
    response = RedirectResponse(url="/plan", status_code=303)
    token = encode_jwt(int(user["id"]))
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,
    )
    return response

# Plan
@app.get("/plan")
def plan(request: Request):
    return templates.TemplateResponse(request=request, name="plan.html", context={"request": request})


@app.get("/api/weather")
def api_weather(lat: float, lon: float):
    base_url = os.getenv("OPENWEATHER_BASE_URL")
    api_key = os.getenv("OPENWEATHER_KEY")
    if not base_url or not api_key:
        raise HTTPException(status_code=500, detail="OpenWeather config missing.")

    query = urlencode({
        "lat": lat,
        "lon": lon,
        "appid": api_key,
        "units": "metric",
        "lang": "fr",
    })
    data = fetch_json(f"{base_url}/weather?{query}")
    return {
        "name": data.get("name"),
        "temp": data["main"]["temp"],
        "description": data["weather"][0]["description"],
    }


@app.get("/api/activities")
def api_activities(lat: float, lon: float):
    api_key = os.getenv("GEOAPIFY_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="GEOAPIFY_KEY missing.")

    query = urlencode({
        "categories": "tourism.sights,entertainment.museum,entertainment.culture,leisure.park",
        "filter": f"circle:{lon},{lat},3000",
        "bias": f"proximity:{lon},{lat}",
        "limit": 3,
        "lang": "fr",
        "apiKey": api_key,
    })
    data = fetch_json(f"https://api.geoapify.com/v2/places?{query}")
    activities = []
    for item in data.get("features", [])[:3]:
        properties = item.get("properties", {})
        categories = properties.get("categories", [])
        activities.append({
            "name": properties.get("name") or properties.get("formatted") or "Lieu sans nom",
            "kind": categories[0] if categories else "",
        })
    return {"activities": activities}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000) 

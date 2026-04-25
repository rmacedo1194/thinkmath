# MVP

Proyecto MVP para ayudar a estudiantes escolares a descubrir, conversar y formalizar un tema de investigación con apoyo de IA.

El sistema tiene dos partes:

- `Frontend/`: aplicación React + TypeScript + Vite
- `backend/`: API FastAPI + PostgreSQL + SQLAlchemy + Alembic

## ¿De qué trata este proyecto?

La idea del proyecto es acompañar a un estudiante desde una entrada muy simple de contexto hasta una propuesta de investigación estructurada.

Hoy el flujo principal es:

1. El estudiante crea una cuenta o inicia sesión.
2. El frontend muestra un formulario corto con una sola pregunta:
   `Escribe 3 intereses que te apasionen`
3. Esa respuesta se guarda y se transforma en contexto para el backend.
4. El backend genera sugerencias iniciales de temas.
5. El estudiante conversa con el bot para refinar el enfoque.
6. El backend genera una propuesta final estructurada.

## Qué hace cada parte

### Frontend

El frontend está pensado como la experiencia del usuario.

Incluye:

- registro e inicio de sesión
- formulario inicial de intereses
- panel del estudiante
- chat con el mentor de investigación
- visualización de propuesta generada
- vistas auxiliares de documentos y feedback

Tecnologías principales:

- React
- TypeScript
- Vite
- React Router
- Tailwind CSS

### Backend

El backend expone la API y se encarga de:

- autenticación
- persistencia de usuarios, estudiantes, encuestas, conversaciones y propuestas
- generación de sugerencias con LLM
- generación de respuestas del chat
- generación de propuesta final

Tecnologías principales:

- FastAPI
- PostgreSQL
- SQLAlchemy
- Alembic
- Pydantic

## Arquitectura general

```text
Frontend (React)
  -> auth/register | auth/login | auth/me | auth/logout
  -> surveys
  -> chat/suggestions
  -> chat
  -> proposals/finalize

Backend (FastAPI)
  -> routers
  -> services
  -> repositories
  -> PostgreSQL
  -> proveedor LLM (Gemini, OpenAI, Ollama o mock)
```

## Flujo real de negocio

### 1. Autenticación

El usuario se registra o inicia sesión.

Rutas principales:

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`
- `POST /api/v1/auth/logout`

El frontend guarda un token bearer y lo envía en las siguientes llamadas.

### 2. Formulario inicial

El estudiante responde una sola pregunta de intereses.

El frontend transforma esa respuesta en:

- `interests`
- `additional_notes`
- metadatos base como curso, metodología y dificultad

Eso se envía a:

- `POST /api/v1/surveys`

### 3. Sugerencias iniciales

Con la encuesta ya guardada, el frontend llama:

- `POST /api/v1/chat/suggestions`

Eso crea una conversación y devuelve:

- `conversation_id`
- primer mensaje del asistente

### 4. Chat

Cada mensaje del alumno se envía a:

- `POST /api/v1/chat`

El backend toma:

- contexto de encuesta
- historial de conversación
- último mensaje del usuario

y responde con una siguiente intervención del mentor.

### 5. Propuesta final

Cuando el alumno tiene suficiente claridad, el frontend llama:

- `POST /api/v1/proposals/finalize`

y el backend devuelve una propuesta estructurada con:

- título
- planteamiento del problema
- pregunta de investigación
- objetivo general
- objetivos específicos
- metodología
- resultado esperado

## Estado actual del LLM

El backend soporta estos modos:

- `gemini`
- `openai`
- `ollama`
- `mock`

En desarrollo:

- si el proveedor configurado no está soportado o está incompleto, puede caer a `mock`
- actualmente Gemini ya está integrado y puede responder de forma real

## Estructura del repositorio

```text
mvp/
  README.md
  .venv/
  Frontend/
    src/
    package.json
    vite.config.ts
  backend/
    app/
      api/
      core/
      database/
      models/
      prompts/
      repositories/
      schemas/
      services/
    alembic/
    tests/
    compose.yaml
    requirements.txt
    .env
```

## Cómo ejecutar el proyecto

### 1. Activar entorno virtual

Desde la raíz del proyecto:

```bash
cd /Users/rogermacedomilla/Documents/mvp
source .venv/bin/activate
```

### 2. Levantar PostgreSQL

```bash
cd backend
docker compose up -d db
```

### 3. Ejecutar migraciones

```bash
cd /Users/rogermacedomilla/Documents/mvp/backend
source ../.venv/bin/activate
alembic upgrade head
```

### 4. Levantar el backend

```bash
cd /Users/rogermacedomilla/Documents/mvp/backend
source ../.venv/bin/activate
uv run uvicorn app.main:app --reload
```

Backend disponible en:

- `http://127.0.0.1:8000`
- docs: `http://127.0.0.1:8000/docs`

### 5. Levantar el frontend

En otra terminal:

```bash
cd /Users/rogermacedomilla/Documents/mvp/Frontend
npm install
npm run dev
```

Frontend disponible en:

- `http://localhost:5173`

## Variables importantes

En `backend/.env`:

- `DATABASE_URL`
- `LLM_PROVIDER`
- `LLM_MODEL`
- `GEMINI_API_KEY`
- `OPENAI_API_KEY`
- `OLLAMA_BASE_URL`
- `CORS_ORIGINS`

## Endpoints más importantes

### Auth

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`
- `POST /api/v1/auth/logout`

### Surveys

- `POST /api/v1/surveys`
- `GET /api/v1/surveys/{survey_id}`
- `GET /api/v1/surveys/student/{student_id}/latest`

### Chat

- `POST /api/v1/chat/suggestions`
- `POST /api/v1/chat`

### Proposals

- `POST /api/v1/proposals/finalize`
- `GET /api/v1/proposals/{proposal_id}`

## Notas importantes

- El frontend de `Frontend/README.md` todavía es el README base de Vite y no describe este proyecto.
- El README de `backend/` cubre detalles de la API, pero el README raíz explica el producto completo.
- Si el navegador tiene datos viejos de pruebas anteriores, puede ser útil limpiar `localStorage`.

## Próximos pasos razonables

- mejorar el dashboard docente con datos reales del backend
- agregar más tests automáticos para auth y chat
- endurecer manejo de errores del frontend
- refinar prompts y estructura de respuestas del mentor

# Manualito

Manualito es una aplicación web y móvil para **comprender manuales de juegos de mesa** a partir de:

- archivos PDF,
- colecciones de imágenes,
- y preguntas en lenguaje natural sobre un manual concreto.

El sistema procesa el contenido del reglamento, persiste el texto por página, construye un índice RAG y permite:

- consultar un resumen estructurado del manual,
- hacer preguntas con fuentes trazables,
- escuchar por audio tanto el resumen como las respuestas,
- gestionar una biblioteca privada o temporal,
- y explorar un repositorio público de manuales ya procesados.

## Estado del proyecto

El repositorio refleja un **MVP funcional avanzado**. El núcleo del sistema ya está implementado y operativo, aunque todavía existen simplificaciones deliberadas, por ejemplo:

- publicación pública sin moderación real,
- procesamiento en `BackgroundTasks` en lugar de una cola dedicada,
- confianza de respuestas basada en autoevaluación del LLM,
- y una suite automatizada todavía limitada.

## Funcionalidades principales

- Backend FastAPI con API REST tipada.
- Frontend Expo/React Native con soporte móvil y web.
- Sesiones autenticadas y sesiones invitadas temporales.
- Subida de manuales en PDF o imágenes.
- OCR adaptativo y extracción de texto nativo de PDFs.
- Persistencia por página en PostgreSQL.
- Chunking por página con trazabilidad.
- Embeddings e indexación semántica en ChromaDB.
- Preguntas y respuestas RAG sobre un único manual.
- Resumen estructurado persistido por manual.
- TTS para resumen y respuestas.
- Repositorio público y biblioteca privada o temporal.
- Historial persistente para usuarios autenticados.

## Arquitectura general

```text
frontend/            App Expo móvil y web
app/                 Backend FastAPI
alembic/             Migraciones de base de datos
tests/               Suite automatizada mínima actual
```

### Backend

- FastAPI
- SQLAlchemy
- Alembic
- PostgreSQL
- ChromaDB
- PaddleOCR + OpenCV
- SentenceTransformers
- Google Gen AI SDK como proveedor LLM actual
- Google Cloud Text-to-Speech para TTS

### Frontend

- Expo
- React Native
- TypeScript
- Expo Router
- TanStack Query
- Zustand
- React Native Paper

## Flujo funcional principal

1. El usuario entra como invitado o autenticado.
2. Crea un manual.
3. Sube un PDF o varias imágenes.
4. Lanza explícitamente el procesamiento.
5. El backend ejecuta OCR o extracción de texto nativo.
6. Se persisten páginas y se genera la portada del manual.
7. Se generan chunks, embeddings e índice vectorial.
8. Se construye o reutiliza el resumen canónico.
9. El usuario consulta el resumen, hace preguntas y reproduce audio.

## Tipos de usuario

### Invitado

- sesión temporal real gestionada por backend,
- manuales `TEMPORARY`,
- límite actual de `2` manuales por sesión,
- límite actual de `12` preguntas por sesión,
- historial del chat solo local por manual en frontend.

### Registrado

- sesión autenticada con token bearer,
- biblioteca persistente,
- historial persistente,
- preferencias de idioma, tema y avatar persistidas,
- posibilidad de solicitar publicación al repositorio público.

## Requisitos

### Backend

- Python 3.10.11 recomendado
- PostgreSQL 15
- Dependencias Python de `requirements.txt`

### Frontend

- Node.js 20+ recomendado
- npm
- Expo CLI vía `npx expo`

### Opcional / externo

- Docker, para levantar PostgreSQL con `docker compose`
- Credenciales Google Cloud con acceso a Vertex AI y Text-to-Speech

## Aviso importante sobre Google Cloud

Manualito depende actualmente de **Google Cloud / Vertex AI** para el LLM y de
**Google Cloud Text-to-Speech** para el audio.

Esto implica que:

- el repositorio **no incluye** un proyecto compartido de Google Cloud,
- el repositorio **no incluye** claves, contraseñas ni credenciales reutilizables,
- y un tercero **no podrá usar el sistema completo** sin configurar su propio proyecto cloud.

Esta decisión es deliberada por motivos de:

- seguridad,
- control de facturación,
- y protección de credenciales académicas o personales.

Si alguien clona el proyecto:

- podrá revisar el código, la arquitectura y el flujo general,
- podrá levantar PostgreSQL, backend y frontend,
- pero necesitará su propia configuración de Google Cloud para usar las funciones completas de
  resumen, preguntas y TTS.

## Configuración

La aplicación usa **`.env`** como archivo real de configuración.

`/.env.example` es una plantilla de referencia. Flujo recomendado:

1. copiar `.env.example` a `.env`
2. ajustar solo las variables necesarias para tu entorno

### Cómo interpretar `.env.example`

La plantilla distingue entre:

- variables **obligatorias** para arrancar backend + PostgreSQL + almacenamiento local,
- variables **obligatorias para funciones cloud**,
- variables **opcionales**,
- y variables **opcionales avanzadas**.

### Variables obligatorias mínimas

Para arrancar el backend local con base de datos y almacenamiento necesitas, como mínimo:

- `DATABASE_URL`
- `STORAGE_DIR`
- `CHROMA_PATH`
- `CHROMA_COLLECTION_NAME`
- `EMBEDDING_MODEL_NAME`
- `AUTH_SECRET_KEY`

Además, la plantilla ya trae valores razonables para desarrollo local en varias de ellas.

### Variables opcionales que pueden dejarse vacías

Estas pueden quedarse vacías sin romper el arranque:

- `EMBEDDING_MODEL_PATH`
- `HF_HOME`
- `HF_HUB_CACHE`
- `TRANSFORMERS_CACHE`
- `SENTENCE_TRANSFORMERS_HOME`

Comportamiento real:

- si `EMBEDDING_MODEL_PATH` está vacío, el sistema usa `EMBEDDING_MODEL_NAME`,
- si las rutas de caché están vacías, las librerías usan la caché por defecto del sistema,
- y si el modelo de embeddings no existe localmente, se descargará automáticamente en el primer uso.

### Variables cloud realmente necesarias

Para usar Manualito de forma completa necesitas configurar correctamente:

- `GOOGLE_CLOUD_PROJECT`
- `GOOGLE_CLOUD_LOCATION`
- `GOOGLE_APPLICATION_CREDENTIALS`
- `GEMINI_MODEL`

Sin eso:

- el sistema puede arrancar parcialmente,
- pero las funciones apoyadas en Vertex AI y Google Cloud TTS no quedarán operativas.

### Proveedor LLM actual

La integración actual del LLM se implementa con **Google Gen AI SDK** sobre **Vertex AI**.

Requisitos prácticos:

- `GOOGLE_CLOUD_PROJECT`
- `GOOGLE_CLOUD_LOCATION`
- credenciales válidas en `GOOGLE_APPLICATION_CREDENTIALS` o ADC equivalente

Sin un proyecto operativo de Google Cloud, el sistema no podrá ofrecer el flujo completo de
resumen y preguntas.

### Proveedor TTS actual

El TTS usa **Google Cloud Text-to-Speech**.

## Qué NO se distribuye con el repositorio

Por seguridad y por control de costes, este repositorio no distribuye:

- un proyecto de Google Cloud ya configurado,
- credenciales reales de servicio,
- claves privadas,
- dumps de base de datos reales,
- ni la carpeta `storage/` con manuales procesados, audios o recursos persistidos del autor.

La demo completa del TFG se ejecuta en el entorno local del autor, que sí contiene su propia
configuración y datos persistidos.

## Puesta en marcha rápida

### 1. Clonar el repositorio

```powershell
git clone <URL_DEL_REPOSITORIO>
cd Manualito
```

### 2. Configurar el backend

Crear entorno virtual:

```powershell
python -m venv venv
```

Activar entorno virtual:

```powershell
venv\Scripts\Activate.ps1
```

Instalar dependencias:

```powershell
pip install -r requirements.txt
```

Crear el archivo real de configuración:

```powershell
Copy-Item .env.example .env
```

Después, edita `.env` y revisa especialmente:

- `DATABASE_URL`
- `AUTH_SECRET_KEY`
- `GOOGLE_CLOUD_PROJECT`
- `GOOGLE_APPLICATION_CREDENTIALS`
- `GOOGLE_CLOUD_LOCATION`

Si quieres ejecutar tests:

```powershell
pip install -r requirements-dev.txt
```

### 3. Levantar PostgreSQL

```powershell
docker compose up -d
```

### 4. Aplicar migraciones

```powershell
python -m alembic upgrade head
```

### 5. Arrancar la API

```powershell
python -m uvicorn app.main:app --reload
```

La API sirve además los archivos de `storage/` como contenido estático.

Si el backend arranca pero no has configurado correctamente Google Cloud:

- algunas rutas o flujos que dependan del LLM y del TTS fallarán en tiempo de uso,
- lo cual es esperable en este proyecto si no existe un proyecto cloud operativo.

### 6. Arrancar el frontend

```powershell
cd frontend
npm install
npx expo start
```

Atajos habituales:

```powershell
npx expo start --web
npx expo start --android
npx expo start --ios
```

## Scripts y comandos útiles

### Backend

Comprobación básica de sintaxis/import:

```powershell
python -m py_compile app\main.py
python -c "from app.main import app; print('routes', len(app.routes))"
```

Migraciones:

```powershell
python -m alembic heads
python -m alembic current
python -m alembic upgrade head
```

Tests:

```powershell
python -m pytest
```

### Frontend

Chequeos habituales:

```powershell
cd frontend
npx tsc --noEmit
npx expo-doctor
npx expo export --platform web
```

## Pruebas actuales

El repositorio ya incluye una base automatizada mínima en `tests/`, centrada sobre todo en:

- chunking por página,
- límites de sesión invitada,
- control de acceso a manuales,
- reglas del resumen persistido,
- y algunos contratos HTTP ligeros.

La validación real del proyecto combina:

- tests automáticos mínimos,
- comprobaciones estáticas,
- y pruebas manuales de flujos completos.

## Limitaciones conocidas

- El procesamiento usa `BackgroundTasks`, no una cola robusta de jobs.
- No existe moderación real del repositorio público.
- La confianza de las respuestas proviene del propio LLM.
- No existe una suite E2E completa.
- Las notificaciones son in-app y no push del sistema operativo.
- El historial persistente solo existe para usuarios autenticados.
- La calidad del OCR depende del tipo de documento y de la imagen de entrada.
- La calidad del TTS depende de las voces configuradas en Google Cloud.

## Roadmap razonable

Líneas de evolución coherentes con el estado actual:

- sistema real de colas para OCR/RAG,
- moderación o revisión de publicaciones públicas,
- tests E2E de frontend y flujos completos,
- mejora de observabilidad del pipeline,
- mejor calibración de la confianza,
- persistencia más rica de preferencias y perfil,
- FAQ o reutilización comunitaria de preguntas por manual público.

## Licencia y uso académico

Repositorio desarrollado en el contexto del TFG asociado a Manualito. Si se va a reutilizar fuera de ese contexto, conviene revisar:

- licencia del repositorio,
- credenciales de terceros,
- y configuración local de servicios externos.

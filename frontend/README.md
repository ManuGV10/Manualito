# Frontend de Manualito

Base inicial del frontend de Manualito con:

- Expo + React Native + TypeScript
- Expo Router
- TanStack Query
- Zustand
- React Native Paper
- estructura `app/`, `features/` y `shared/`

## Estado actual

Este scaffold deja preparada la base del proyecto y varias pantallas mínimas conectadas al backend actual:

- entry flow con continuar como invitado
- login y registro
- biblioteca de manuales
- repositorio público
- detalle de manual
- chat/preguntas
- pantalla de subida inicial
- ajustes

La sesión local ya distingue dos modos funcionales reales:

- invitado con sesión temporal y manuales `TEMPORARY`
- registrado con bearer token y biblioteca privada

## Arranque previsto

Cuando Node.js y npm estén disponibles en el entorno:

```bash
cd frontend
npm install
npm run start
```

## Variable de entorno

El cliente API usa `EXPO_PUBLIC_API_URL`.

Ejemplo:

```bash
EXPO_PUBLIC_API_URL=http://localhost:8000
```

Si no se define, el proyecto usa por defecto `http://localhost:8000`.

## Nota sobre versiones

Las versiones declaradas en `package.json` sirven como punto de partida razonable para este scaffold. Si al instalar dependencias Expo exige alinear versiones con un SDK distinto, conviene regenerar el lockfile y ajustar los paquetes al SDK finalmente elegido.

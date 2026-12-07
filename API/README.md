# MiPrimeraAPI

Proyecto de práctica para aprender a componer y ejecutar dos servicios mediante Docker Compose.

La solución contiene una API desarrollada con FastAPI y una interfaz web que se comunica con ella.

## Requisitos

- Docker instalado.
- Docker Compose disponible.
- Python 3.11 o superior.
- Puertos 8000 y 8080 libres.

## Configuración

1. Copiar `.env.example` y crear un archivo llamado `.env`.
2. Completar las variables necesarias.

Variables:

- `GEMINI_API_KEY`: clave secreta de Gemini. Puede quedar vacía si la práctica no utiliza Gemini.
- `ENTORNO`: entorno de ejecución. Por defecto es `desarrollo`.

El archivo `.env` contiene información privada y no debe subirse a GitHub.

## Cómo arrancar

Desde la raíz del proyecto ejecutar:

```bash
docker compose up -d --build
```

La API estará disponible en:

http://127.0.0.1:8000

La documentación de FastAPI estará disponible en:

http://127.0.0.1:8000/docs

La interfaz estará disponible en:

http://127.0.0.1:8080

## Cómo comprobar que funciona

- La API debe responder en `/salud`.
- La interfaz debe mostrar la página principal.
- La interfaz debe poder enviar preguntas a la API.
- Los servicios se encuentran definidos en `compose.yaml`.

Los archivos `buscar_secretos.py`, `verificar_stack.py` y `verificar_entrega.py` permiten realizar comprobaciones adicionales.

## Cómo detener

Para detener los servicios:

```bash
docker compose down
```

## Problemas frecuentes

- **Puerto ocupado:** otro programa está utilizando el puerto 8000 o 8080. Se debe liberar o cambiar el puerto publicado.
- **Error 502:** la interfaz no logra comunicarse con la API. Revisar que `API_URL` sea `http://api:8000`.
- **Error de construcción:** comprobar que los Dockerfiles y los archivos `requirements.txt` estén en las carpetas correspondientes.
- **Error de configuración:** comprobar que exista el archivo `.env` y que las variables estén correctamente escritas.
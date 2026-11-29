from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from .models import AskRequest, AskResponse
from .seguridad import ErrorAPI, verificar_token

app = FastAPI(title="Asistente IA Accionista", version="0.1.0") 

@app.exception_handler(ErrorAPI)
async def manejar_error_api(request: Request, exc: ErrorAPI) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.error, "message": exc.detail},
        headers=exc.headers,
    )

@app.post("/ask", response_model=AskResponse, dependencies=[Depends(verificar_token)])
def ask(request: AskRequest) -> AskResponse:
    return AskResponse(output=f"Respuesta a: {request.input}")

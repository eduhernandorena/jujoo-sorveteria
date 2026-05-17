# API Principal do Jujoo Sorveteria
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from src.api.routes import produtos, estoque, caixa, vendas, compras, producao, relatorios, monitor
from src.core.config import API_TITLE, API_VERSION, CORS_ORIGINS
from src.utils.logger import logger

# Criar aplicação FastAPI
app = FastAPI(
    title=API_TITLE,
    version=API_VERSION,
    description="Sistema de gerenciamento para sorveterias"
)

PROJECT_ROOT = Path(__file__).parent.parent.parent
LEGACY_FRONTEND_PATH = PROJECT_ROOT / "frontend.html"
MODULAR_FRONTEND_DIR = PROJECT_ROOT / "frontend"
MODULAR_FRONTEND_INDEX = MODULAR_FRONTEND_DIR / "index.html"

# Configurar CORS
if CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    logger.info("CORS não configurado (CORS_ORIGINS vazio); origens explícitas necessárias para habilitar CORS.")

# Rota para o frontend
@app.get("/frontend")
def get_frontend():
    """Serve o frontend HTML legado."""
    if not LEGACY_FRONTEND_PATH.exists():
        raise HTTPException(status_code=404, detail="Frontend nao disponivel")
    return FileResponse(LEGACY_FRONTEND_PATH)


@app.get("/app")
def get_modular_frontend():
    """Serve o novo frontend modular."""
    if not MODULAR_FRONTEND_INDEX.exists():
        raise HTTPException(status_code=404, detail="Frontend modular nao disponivel")
    return FileResponse(MODULAR_FRONTEND_INDEX)


if MODULAR_FRONTEND_DIR.exists():
    app.mount("/app/assets", StaticFiles(directory=MODULAR_FRONTEND_DIR), name="app-assets")
else:
    logger.info("Frontend modular nao encontrado; rota /app/assets nao sera montada.")

# Incluir routers
app.include_router(produtos.router, prefix="/api")
app.include_router(estoque.router, prefix="/api")
app.include_router(caixa.router, prefix="/api")
app.include_router(vendas.router, prefix="/api")
app.include_router(compras.router, prefix="/api")
app.include_router(producao.router, prefix="/api")
app.include_router(relatorios.router, prefix="/api")
app.include_router(monitor.router, prefix="/api")


@app.get("/")
def root():
    """Rota raiz"""
    return {
        "nome": API_TITLE,
        "versao": API_VERSION,
        "status": "online",
        "documentacao": "/docs"
    }


@app.get("/health")
def health_check():
    """Health check"""
    return {"status": "healthy"}


# Evento de startup
@app.on_event("startup")
async def startup_event():
    logger.info(f"Iniciando {API_TITLE} v{API_VERSION}")


# Evento de shutdown
@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Encerrando API")


if __name__ == "__main__":
    import uvicorn
    from src.core.config import API_HOST, API_PORT
    
    uvicorn.run(app, host=API_HOST, port=API_PORT)

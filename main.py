from fastapi import FastAPI, UploadFile, File, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
import shutil
import os
from datetime import datetime

from ocr_utils import run_ocr, get_reader
from webhook import send_webhook
from database import init_db, save_product, get_product_by_lote, get_all_products

app = FastAPI(title="API OCR Vencimiento")

# Habilitar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Verificar que existe la carpeta static
STATIC_DIR = "static"
if not os.path.exists(STATIC_DIR):
    print(f"⚠️  Creando carpeta {STATIC_DIR}...")
    os.makedirs(STATIC_DIR)

INDEX_PATH = os.path.join(STATIC_DIR, "index.html")
if not os.path.exists(INDEX_PATH):
    print(f"⚠️  Advertencia: {INDEX_PATH} no existe")


# Modelo para recibir datos del producto
class ProductoData(BaseModel):
    nombre: str
    lote: str
    stock: int


# Inicializar EasyOCR y base de datos al arrancar
@app.on_event("startup")
async def startup_event():
    """Pre-carga el modelo de EasyOCR y la base de datos al iniciar"""
    print("🚀 Iniciando servidor...")
    print(f"📁 Carpeta static: {os.path.abspath(STATIC_DIR)}")
    print(f"📄 Index.html: {os.path.abspath(INDEX_PATH)}")
    
    if os.path.exists(INDEX_PATH):
        print("✅ index.html encontrado")
    else:
        print("❌ index.html NO encontrado")
    
    # Inicializar base de datos
    init_db()
    print("✅ Base de datos inicializada")
    
    # Cargar modelo OCR
    get_reader()
    print("✅ Servidor listo")


# Ruta principal que sirve el HTML
@app.get("/", response_class=HTMLResponse)
async def root():
    """Sirve el archivo index.html"""
    if not os.path.exists(INDEX_PATH):
        return """
        <html>
            <body style="font-family: Arial; padding: 50px; text-align: center;">
                <h1>❌ Error</h1>
                <p>El archivo index.html no existe en la carpeta static/</p>
                <p>Crea el archivo: <code>static/index.html</code></p>
            </body>
        </html>
        """
    
    return FileResponse(INDEX_PATH)


# Health check
@app.get("/health")
async def health():
    """Verifica que el servidor está funcionando"""
    return {
        "status": "ok",
        "static_dir_exists": os.path.exists(STATIC_DIR),
        "index_html_exists": os.path.exists(INDEX_PATH)
    }


@app.post("/procesar-imagen")
async def procesar_imagen(file: UploadFile = File(...)):
    """Procesa imagen OCR sin guardar en base de datos"""
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="El archivo debe ser una imagen")
    
    temp_path = f"temp_{file.filename}"

    try:
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        resultado = run_ocr(temp_path)

        return {
            "resultado": resultado,
            "mensaje": "Imagen procesada. Complete los datos del producto para guardar."
        }
    
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


@app.post("/registrar-producto")
async def registrar_producto(
    file: UploadFile = File(...),
    nombre: str = Form(...),
    lote: str = Form(...),
    stock: int = Form(...)
):
    """Registra un producto con OCR y lo guarda en la base de datos"""
    
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="El archivo debe ser una imagen")
    
    temp_path = f"temp_{file.filename}"

    try:
        # Guardar archivo temporal
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Ejecutar OCR
        resultado = run_ocr(temp_path)

        # Preparar datos para webhook
        payload = {
            "fecha_actual": datetime.now().strftime("%Y-%m-%d"),
            "producto": {
                "nombre": nombre,
                "lote": lote,
                "stock": stock,
                "fecha_vencimiento": resultado.get("fecha_vencimiento"),
                "estado_producto": resultado.get("estado"),
            },
            "ocr": {
                "texto_extraido": resultado.get("texto_ocr")
            }
        }

        # Enviar webhook
        webhook_resp = send_webhook(payload)

        # Guardar en base de datos
        producto_id = save_product(
            nombre=nombre,
            lote=lote,
            stock=stock,
            fecha_vencimiento=resultado.get("fecha_vencimiento"),
            estado=resultado.get("estado"),
            texto_ocr=resultado.get("texto_ocr")
        )

        return {
            "success": True,
            "producto_id": producto_id,
            "resultado": resultado,
            "webhook": webhook_resp,
            "mensaje": "Producto registrado exitosamente"
        }
    
    except Exception as e:
        import traceback
        error_detail = f"Error al procesar: {str(e)}\n{traceback.format_exc()}"
        print(error_detail)
        raise HTTPException(status_code=500, detail=str(e))
    
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)


@app.get("/consultar-lote/{lote}")
async def consultar_lote(lote: str):
    """Consulta un producto por número de lote"""
    producto = get_product_by_lote(lote)
    
    if not producto:
        raise HTTPException(status_code=404, detail="Lote no encontrado")
    
    return {
        "success": True,
        "producto": producto
    }


@app.get("/listar-productos")
async def listar_productos():
    """Lista todos los productos registrados"""
    productos = get_all_products()
    
    return {
        "success": True,
        "total": len(productos),
        "productos": productos
    }
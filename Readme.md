# 📦 Sistema de Gestión de Vencimientos con OCR

Sistema completo para registrar y gestionar productos con fechas de vencimiento utilizando tecnología OCR (Reconocimiento Óptico de Caracteres) para extraer automáticamente las fechas de las imágenes.

## 🎯 Características

- **OCR Avanzado**: Extracción automática de fechas de vencimiento desde imágenes
- **Múltiples formatos de fecha**: Detecta más de 15 formatos diferentes (DD/MM/YYYY, MMM/YYYY, etc.)
- **Preprocesamiento inteligente**: 9 técnicas de procesamiento de imagen para mejorar la precisión
- **Base de datos MySQL**: Almacenamiento persistente de productos
- **API REST**: Endpoints completos para integración
- **Interfaz web moderna**: UI responsive con drag & drop
- **Clasificación automática**: Estados (Vigente, Próximo a vencer, Vencido)
- **Webhooks**: Integración con n8n u otros servicios
- **Consultas por lote**: Sistema de búsqueda y tracking

## 🛠️ Tecnologías

- **Backend**: FastAPI, Python 3.8+
- **OCR**: EasyOCR, OpenCV
- **Base de datos**: MySQL
- **Frontend**: HTML5, CSS3, JavaScript vanilla
- **Procesamiento**: Pillow, NumPy

## 📋 Requisitos Previos

- Python 3.8 o superior
- MySQL 5.7 o superior
- 4GB RAM mínimo (recomendado 8GB para OCR)
- Espacio en disco: ~2GB para modelos de OCR

## 🚀 Instalación

### 1. Clonar el repositorio

```bash
git clone <tu-repositorio>
cd sistema-vencimientos-ocr
```

### 2. Crear entorno virtual

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Configurar base de datos

Edita el archivo `database.py` con tus credenciales:

```python
DB_CONFIG = {
    'host': 'localhost',          # Tu host de MySQL
    'database': 'productos_db',   # Nombre de tu base de datos
    'user': 'tu_usuario',         # Tu usuario MySQL
    'password': 'tu_password'     # Tu contraseña
}
```

Crea la base de datos en MySQL:

```sql
CREATE DATABASE productos_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 5. Configurar webhook (opcional)

Edita el archivo `webhook.py`:

```python
WEBHOOK_URL = "https://tu-webhook-url.com/webhook"
```

O configura como variable de entorno:

```bash
export WEBHOOK_URL="https://tu-webhook-url.com/webhook"
```

### 6. Crear carpeta static

```bash
mkdir static
```

Copia el archivo `index.html` a la carpeta `static/`:

```bash
cp index.html static/
```

## ▶️ Ejecución

### Iniciar el servidor

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Acceder a la aplicación

- **Interfaz Web**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## 📖 Uso

### Interfaz Web

1. **Registrar Producto**:
   - Completa nombre, lote y stock
   - Arrastra o selecciona una imagen con fecha de vencimiento
   - Click en "Registrar Producto"
   - El sistema extraerá automáticamente la fecha

2. **Consultar por Lote**:
   - Ingresa el número de lote
   - Click en "Buscar"
   - Visualiza toda la información del producto

### API Endpoints

#### Registrar producto
```bash
POST /registrar-producto
Content-Type: multipart/form-data

Parámetros:
- file: imagen (JPG, PNG, JPEG)
- nombre: string
- lote: string
- stock: integer
```

#### Consultar por lote
```bash
GET /consultar-lote/{lote}

Ejemplo:
curl http://localhost:8000/consultar-lote/LOT-2024-001
```

#### Listar todos los productos
```bash
GET /listar-productos

Ejemplo:
curl http://localhost:8000/listar-productos
```

#### Procesar imagen (sin guardar)
```bash
POST /procesar-imagen
Content-Type: multipart/form-data

Parámetros:
- file: imagen
```

## 🔍 Formatos de Fecha Soportados

El sistema detecta automáticamente estos formatos:

- `DD/MM/YYYY` - 25/12/2024
- `DD-MM-YYYY` - 25-12-2024
- `DD MMM YYYY` - 25 DIC 2024
- `MMM/YYYY` - DIC/2024
- `DDMMYY` - 251224
- `F.V: MM/YYYY` - F.V: 12/2024
- `VENCE: MMM YYYY` - VENCE: DIC 2024
- Y más de 10 formatos adicionales

## 🎨 Estados del Producto

- **✅ Vigente**: Más de 7 días para vencer
- **⚠️ Próximo a vencer**: 7 días o menos para vencer
- **❌ Vencido**: Fecha de vencimiento pasada
- **❓ No encontrada**: No se detectó fecha en la imagen

## 🗄️ Estructura de la Base de Datos

```sql
CREATE TABLE productos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(255) NOT NULL,
    lote VARCHAR(100) UNIQUE NOT NULL,
    stock INT NOT NULL,
    fecha_vencimiento DATE NULL,
    estado VARCHAR(50),
    texto_ocr TEXT,
    fecha_registro DATETIME NOT NULL,
    ultima_actualizacion DATETIME NOT NULL,
    INDEX idx_lote (lote),
    INDEX idx_fecha_vencimiento (fecha_vencimiento)
);
```

## 📁 Estructura del Proyecto

```
sistema-vencimientos-ocr/
│
├── main.py                 # Aplicación FastAPI principal
├── database.py            # Conexión y operaciones MySQL
├── ocr_utils.py          # Lógica OCR y procesamiento
├── webhook.py            # Integración con webhooks
├── requirements.txt      # Dependencias Python
├── README.md            # Este archivo
│
├── static/
│   └── index.html       # Interfaz web
│
└── temp_*.jpg           # Archivos temporales (auto-eliminados)
```

## 🔧 Configuración Avanzada

### Variables de Entorno

Crea un archivo `.env`:

```bash
WEBHOOK_URL=https://tu-webhook.com/endpoint
DB_HOST=localhost
DB_NAME=productos_db
DB_USER=usuario
DB_PASSWORD=password
```

### Optimización OCR

Para mejorar precisión en `ocr_utils.py`:

```python
# Cambiar idiomas soportados
reader = easyocr.Reader(['es', 'en', 'pt'], gpu=True)  # Añadir portugués, usar GPU

# Ajustar preprocesamiento
clahe = cv2.createCLAHE(clipLimit=4.0, tileGridSize=(8, 8))  # Más contraste
```

## 🐛 Solución de Problemas

### Error de conexión MySQL
```
Error: Can't connect to MySQL server
```
**Solución**: Verifica que MySQL esté corriendo y las credenciales sean correctas.

### EasyOCR no encuentra texto
```
Texto extraído: No se detectó texto
```
**Solución**: 
- Asegúrate que la imagen tenga buena calidad
- La fecha debe ser clara y legible
- Prueba con mejor iluminación

### Puerto 8000 ocupado
```
Error: Address already in use
```
**Solución**: Cambia el puerto o mata el proceso:
```bash
# Windows
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Linux/Mac
lsof -ti:8000 | xargs kill -9
```



## 📝 Notas

- Los modelos de EasyOCR se descargan automáticamente en la primera ejecución (~1-2GB)
- El sistema actualiza automáticamente productos con lotes duplicados
- Las imágenes temporales se eliminan después de procesar
- Recomendado usar imágenes con resolución mínima de 800x600px



## 👥 Autor

 - [@Dyland-Rada](https://github.com/Dyland-Rada)



---

⭐ Si este proyecto te fue útil, considera darle una estrella en GitHub
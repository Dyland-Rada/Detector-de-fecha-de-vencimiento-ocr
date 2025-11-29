import easyocr
from PIL import Image, ImageEnhance, ImageFilter
import re
from datetime import datetime, timedelta
from dateutil import parser
import cv2
import numpy as np
import sys
import os

# Inicializar EasyOCR una sola vez (global)
reader = None

def get_reader():
    """Obtiene o inicializa el lector de EasyOCR"""
    global reader
    if reader is None:
        print("🔄 Inicializando EasyOCR (primera vez)...")
        reader = easyocr.Reader(['es', 'en'], gpu=False)
        print("✅ EasyOCR listo")
    return reader


# -------------------- MAPEO DE MESES --------------------
MESES_ES = {
    "ENE": "JAN", "ENERO": "JAN",
    "FEB": "FEB", "FEBRERO": "FEB",
    "MAR": "MAR", "MARZO": "MAR",
    "ABR": "APR", "ABRIL": "APR",
    "MAY": "MAY", "MAYO": "MAY",
    "JUN": "JUN", "JUNIO": "JUN",
    "JUL": "JUL", "JULIO": "JUL",
    "AGO": "AUG", "AGOSTO": "AUG",
    "SEP": "SEP", "SET": "SEP", "SEPTIEMBRE": "SEP",
    "OCT": "OCT", "OCTUBRE": "OCT",
    "NOV": "NOV", "NOVIEMBRE": "NOV",
    "DIC": "DEC", "DICIEMBRE": "DEC"
}

def normalize_months(text):
    """Normaliza los meses en español a inglés"""
    text_up = text.upper()
    # Eliminar puntos después de abreviaturas de meses
    text_up = re.sub(r'\b(ENE|FEB|MAR|ABR|MAY|JUN|JUL|AGO|SEP|SET|OCT|NOV|DIC)\.', r'\1', text_up)
    
    for es, en in MESES_ES.items():
        text_up = re.sub(rf"\b{es}\b", en, text_up, flags=re.IGNORECASE)
    return text_up


# -------------------- SUPER PREPROCESAMIENTO OCR --------------------
def upscale_image(img):
    """Aumenta la resolución para mejorar OCR"""
    return cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)


def preprocess_full(image_path):
    """Aplica varios preprocesamientos y devuelve una lista de imágenes"""
    img = cv2.imread(image_path)
    if img is None:
        return []

    imgs = []
    original = img.copy()

    try:
        # 1. Escala de grises
        gray = cv2.cvtColor(original, cv2.COLOR_BGR2GRAY)

        # 2. Upscale ×2
        big = upscale_image(gray)

        # 3. Filtro bilateral (mantiene bordes)
        bilateral = cv2.bilateralFilter(big, 11, 75, 75)

        # 4. CLAHE (contraste fuerte)
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        clahe_img = clahe.apply(bilateral)

        # 5. Sharpen extremo
        kernel_sharp = np.array([
            [-1, -1, -1],
            [-1,  9, -1],
            [-1, -1, -1]
        ])
        sharp = cv2.filter2D(clahe_img, -1, kernel_sharp)

        # 6. Threshold Otsu
        _, otsu = cv2.threshold(sharp, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        # 7. Adaptive threshold
        adaptive = cv2.adaptiveThreshold(
            sharp, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 21, 5
        )

        # 8. Invertida
        inverted = cv2.bitwise_not(otsu)

        # 9. Dilate/Erode
        kernel = np.ones((2, 2), np.uint8)
        dilated = cv2.dilate(otsu, kernel, iterations=1)
        eroded = cv2.erode(otsu, kernel, iterations=1)

        imgs = [
            big, bilateral, clahe_img, sharp, otsu,
            adaptive, inverted, dilated, eroded
        ]

    except Exception as e:
        print("Error en preprocesamiento:", e)

    return imgs


# -------------------- OCR MULTI-MÉTODO --------------------
def apply_ocr(image_path: str):
    """Ejecuta OCR con EasyOCR usando múltiples preprocesamientos"""

    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Imagen no encontrada: {image_path}")

    reader = get_reader()
    all_texts = []

    print("\n🔍 Analizando imagen:", image_path)

    # 1. OCR en imagen original
    try:
        result = reader.readtext(image_path, detail=0)
        text_original = " ".join(result)
        if text_original.strip():
            all_texts.append(text_original)
            print(f"✓ OCR en imagen original")
    except Exception as e:
        print(f"⚠️  Error en imagen original: {e}")

    # 2. OCR con preprocesamientos
    pre_imgs = preprocess_full(image_path)
    
    for idx, im in enumerate(pre_imgs):
        try:
            result = reader.readtext(im, detail=0)
            text = " ".join(result)
            if text.strip():
                all_texts.append(text)
                print(f"✓ OCR con preprocesado #{idx}")
        except Exception as e:
            print(f"⚠️  Error en preprocesado #{idx}: {e}")

    combined = "\n".join(all_texts)
    print("\n📝 Texto total extraído:", len(combined), "caracteres")

    return combined.strip() if combined.strip() else "No se detectó texto"


# -------------------- EXTRACCIÓN DE FECHAS --------------------
def extract_expiration_date(texto: str):
    """Extrae fecha de vencimiento del texto OCR"""

    texto = texto.replace("\n", " ")
    texto = " ".join(texto.split())
    texto = normalize_months(texto)

    print("\n🔎 Buscando fechas en OCR...")

    patrones = [
        # Nuevos patrones para los casos detectados
        (r"F[\.\s]*[FU][\.\s]*[:\s]*(\d{1,2})\s*/\s*(\d{4})", "F.F. o F.U. MM/YYYY"),
        (r"F[\.\s]*V[\.\s]*[:\s]*(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[\.\/\s]*(\d{4})", "FV MMM/YYYY"),
        (r"F[\.\s]*F[\.\s]*[:\s]*(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[\.\/\s]*(\d{4})", "FF MMM/YYYY"),
        (r"VENCE[:\s]*(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\s+(\d{4})", "VENCE MES YYYY"),
        (r"VENCE[:\s]*(\d{1,2})\s*/\s*(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\s*/\s*(\d{4})", "VENCE DD/MES/YYYY"),
        (r"VEN[\.\s]+(\d{1,2})\s+(\d{1,2})\s+(\d{1,2})\b", "VEN DD MM YY"),
        (r"\b(\d{1,2})\s+(\d{1,2})\s+(\d{1,2})\s+\d{1,2}[:]\d{1,2}\b", "DD MM YY HH:MM"),
        
        # Patrones originales mejorados
        (r"EXP[:\s]*(\d{1,2})\s+(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\s+(\d{2,4})", "EXP DD MMM YY"),
        (r"VEN[C|T]?[:\s]*(\d{1,2})\s+(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\s+(\d{2,4})", "VENC DD MMM YY"),
        (r"\b(\d{1,2})\s+(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\s+(\d{2,4})\b", "DD MMM YY"),
        (r"\b(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)\s+(\d{1,2})\s+(\d{2,4})\b", "MMM DD YY"),
        (r"(\d{1,2})[-/](JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)[-/](\d{2,4})", "DD-MMM-YY"),
        (r"\b(\d{1,2})[-/](\d{1,2})[-/](\d{2,4})\b", "DD/MM/YY"),
        (r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", "YYYY-MM-DD"),
        (r"(\d{1,2})[-/](\d{4})", "MM/YYYY"),
        (r"EXP[:\s]*([0-3]\d)([0-1]\d)(\d{2})", "EXP DDMMYY"),
        (r"\b([0-3]\d)([0-1]\d)(\d{2})\b", "DDMMYY")
    ]

    for patron, nombre in patrones:
        encontrado = re.findall(patron, texto.upper(), re.IGNORECASE)
        if encontrado:
            for f in encontrado:
                try:
                    # Nuevos formatos
                    if nombre in ["F.F. o F.U. MM/YYYY", "MM/YYYY"]:
                        mes = int(f[0])
                        año = int(f[1])
                        # Usar último día del mes
                        if mes == 12:
                            fecha = datetime(año, mes, 31)
                        else:
                            fecha = datetime(año, mes + 1, 1) - timedelta(days=1)
                        return fecha
                    
                    elif nombre in ["FV MMM/YYYY", "FF MMM/YYYY"]:
                        mes_str = f[0]
                        año = int(f[1])
                        fecha_str = f"01 {mes_str} {año}"
                        fecha = parser.parse(fecha_str, dayfirst=True)
                        # Último día del mes
                        if fecha.month == 12:
                            fecha = fecha.replace(day=31)
                        else:
                            next_month = fecha.replace(month=fecha.month + 1, day=1)
                            fecha = next_month - timedelta(days=1)
                        return fecha
                    
                    elif nombre == "VENCE MES YYYY":
                        mes_str = f[0]
                        año = int(f[1])
                        fecha_str = f"01 {mes_str} {año}"
                        fecha = parser.parse(fecha_str, dayfirst=True)
                        # Último día del mes
                        if fecha.month == 12:
                            fecha = fecha.replace(day=31)
                        else:
                            next_month = fecha.replace(month=fecha.month + 1, day=1)
                            fecha = next_month - timedelta(days=1)
                        return fecha
                    
                    elif nombre == "VENCE DD/MES/YYYY":
                        fecha_str = f"{f[0]} {f[1]} {f[2]}"
                        fecha = parser.parse(fecha_str, dayfirst=True)
                        return fecha
                    
                    elif nombre in ["VEN DD MM YY", "DD MM YY HH:MM"]:
                        d, m, y = int(f[0]), int(f[1]), int(f[2])
                        y = 2000 + y if y < 50 else 1900 + y
                        fecha = datetime(y, m, d)
                        return fecha

                    # Compactos tipo DDMMYY
                    elif nombre in ["DDMMYY", "EXP DDMMYY"]:
                        d, m, y = f
                        y = int(y)
                        y = 2000 + y if y < 50 else 1900 + y
                        fecha = datetime(y, int(m), int(d))
                        return fecha

                    # Fechas normales
                    elif nombre in ["EXP DD MMM YY", "VENC DD MMM YY", "DD MMM YY"]:
                        fecha_str = f"{f[0]} {f[1]} {f[2]}"
                    elif nombre == "MMM DD YY":
                        fecha_str = f"{f[1]} {f[0]} {f[2]}"
                    elif nombre == "DD-MMM-YY":
                        fecha_str = f"{f[0]}-{f[1]}-{f[2]}"
                    elif nombre == "DD/MM/YY":
                        fecha_str = f"{f[0]}/{f[1]}/{f[2]}"
                    elif nombre == "YYYY-MM-DD":
                        fecha_str = f"{f[0]}-{f[1]}-{f[2]}"
                    else:
                        fecha_str = " ".join(f)

                    fecha = parser.parse(fecha_str, dayfirst=True, fuzzy=True)

                    # Ajuste de año corto
                    if fecha.year < 100:
                        fecha = fecha.replace(year=2000 + fecha.year if fecha.year < 50 else 1900 + fecha.year)

                    return fecha

                except Exception as e:
                    print(f"⚠️  Error parseando {nombre}: {f} - {e}")
                    continue

    return None


# -------------------- CLASIFICACIÓN DEL ESTADO --------------------
def classify_status(fecha_vencimiento: datetime):
    hoy = datetime.now()

    if fecha_vencimiento < hoy:
        return "Vencido"
    elif (fecha_vencimiento - hoy).days <= 7:
        return "Próximo a vencer"
    else:
        return "Vigente"


# -------------------- FUNCIÓN PRINCIPAL --------------------
def run_ocr(image_path: str):
    try:
        print("\n============================================================")
        print("🚀 INICIANDO ANÁLISIS OCR")
        print("============================================================")

        texto = apply_ocr(image_path)
        fecha = extract_expiration_date(texto)

        if fecha is None:
            print("\n❌ Fecha no encontrada\n")
            return {
                "texto_ocr": texto[:800],
                "fecha_vencimiento": None,
                "estado": "No encontrada"
            }

        estado = classify_status(fecha)

        print("\n✅ RESULTADO")
        print("Fecha:", fecha.strftime("%Y-%m-%d"))
        print("Estado:", estado)

        return {
            "texto_ocr": texto[:800],
            "fecha_vencimiento": fecha.strftime("%Y-%m-%d"),
            "estado": estado
        }

    except Exception as e:
        return {
            "texto_ocr": f"Error: {str(e)}",
            "fecha_vencimiento": None,
            "estado": "Error"
        }
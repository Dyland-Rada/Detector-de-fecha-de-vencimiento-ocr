import mysql.connector
from mysql.connector import Error
from datetime import datetime
from typing import Optional, List, Dict

# Configuración de la base de datos MySQL
DB_CONFIG = {
    'host': 'hostbd',
    'database': 'name database',
    'user': 'usuariobd',
    'password': 'password'
}


def get_connection():
    """Obtiene una conexión a la base de datos MySQL"""
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        if connection.is_connected():
            return connection
    except Error as e:
        print(f"❌ Error al conectar a MySQL: {e}")
        return None


def init_db():
    """Inicializa la base de datos y crea la tabla si no existe"""
    conn = get_connection()
    if not conn:
        print("❌ No se pudo conectar a la base de datos")
        return
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS productos (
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
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        conn.commit()
        print("✅ Tabla 'productos' creada/verificada en MySQL")
        
        # Verificar conexión
        cursor.execute("SELECT DATABASE()")
        db_name = cursor.fetchone()
        print(f"✅ Conectado a la base de datos: {db_name[0]}")
        
    except Error as e:
        print(f"❌ Error al crear tabla: {e}")
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def save_product(
    nombre: str,
    lote: str,
    stock: int,
    fecha_vencimiento: Optional[str],
    estado: str,
    texto_ocr: str
) -> int:
    """Guarda un producto en la base de datos MySQL"""
    conn = get_connection()
    if not conn:
        raise Exception("No se pudo conectar a la base de datos")
    
    try:
        cursor = conn.cursor()
        fecha_actual = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Intentar insertar
        try:
            query = """
                INSERT INTO productos 
                (nombre, lote, stock, fecha_vencimiento, estado, texto_ocr, fecha_registro, ultima_actualizacion)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query, (
                nombre, lote, stock, fecha_vencimiento, estado, 
                texto_ocr, fecha_actual, fecha_actual
            ))
            conn.commit()
            producto_id = cursor.lastrowid
            print(f"✅ Producto guardado con ID: {producto_id}")
            return producto_id
            
        except mysql.connector.IntegrityError:
            # Si el lote ya existe, actualizar el registro
            query = """
                UPDATE productos 
                SET nombre = %s, stock = %s, fecha_vencimiento = %s, 
                    estado = %s, texto_ocr = %s, ultima_actualizacion = %s
                WHERE lote = %s
            """
            cursor.execute(query, (
                nombre, stock, fecha_vencimiento, estado, 
                texto_ocr, fecha_actual, lote
            ))
            conn.commit()
            
            # Obtener el ID del producto actualizado
            cursor.execute("SELECT id FROM productos WHERE lote = %s", (lote,))
            result = cursor.fetchone()
            producto_id = result[0] if result else None
            print(f"⚠️ Producto con lote {lote} actualizado (ID: {producto_id})")
            return producto_id
    
    except Error as e:
        print(f"❌ Error al guardar producto: {e}")
        raise Exception(f"Error en base de datos: {e}")
    
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def get_product_by_lote(lote: str) -> Optional[Dict]:
    """Obtiene un producto por su número de lote"""
    conn = get_connection()
    if not conn:
        return None
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        query = "SELECT * FROM productos WHERE lote = %s"
        cursor.execute(query, (lote,))
        
        producto = cursor.fetchone()
        
        if producto:
            # Convertir fechas a string para JSON
            if producto['fecha_vencimiento']:
                producto['fecha_vencimiento'] = producto['fecha_vencimiento'].strftime("%Y-%m-%d")
            if producto['fecha_registro']:
                producto['fecha_registro'] = producto['fecha_registro'].strftime("%Y-%m-%d %H:%M:%S")
            if producto['ultima_actualizacion']:
                producto['ultima_actualizacion'] = producto['ultima_actualizacion'].strftime("%Y-%m-%d %H:%M:%S")
        
        return producto
    
    except Error as e:
        print(f"❌ Error al consultar producto: {e}")
        return None
    
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def get_all_products() -> List[Dict]:
    """Obtiene todos los productos ordenados por fecha de registro"""
    conn = get_connection()
    if not conn:
        return []
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        query = """
            SELECT * FROM productos 
            ORDER BY fecha_registro DESC
        """
        cursor.execute(query)
        
        productos = cursor.fetchall()
        
        # Convertir fechas a string para JSON
        for producto in productos:
            if producto['fecha_vencimiento']:
                producto['fecha_vencimiento'] = producto['fecha_vencimiento'].strftime("%Y-%m-%d")
            if producto['fecha_registro']:
                producto['fecha_registro'] = producto['fecha_registro'].strftime("%Y-%m-%d %H:%M:%S")
            if producto['ultima_actualizacion']:
                producto['ultima_actualizacion'] = producto['ultima_actualizacion'].strftime("%Y-%m-%d %H:%M:%S")
        
        return productos
    
    except Error as e:
        print(f"❌ Error al listar productos: {e}")
        return []
    
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def delete_product(lote: str) -> bool:
    """Elimina un producto por su lote"""
    conn = get_connection()
    if not conn:
        return False
    
    try:
        cursor = conn.cursor()
        
        query = "DELETE FROM productos WHERE lote = %s"
        cursor.execute(query, (lote,))
        conn.commit()
        
        deleted = cursor.rowcount > 0
        
        if deleted:
            print(f"✅ Producto con lote {lote} eliminado")
        else:
            print(f"⚠️ No se encontró producto con lote {lote}")
        
        return deleted
    
    except Error as e:
        print(f"❌ Error al eliminar producto: {e}")
        return False
    
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()


def test_connection():
    """Prueba la conexión a la base de datos"""
    conn = get_connection()
    if conn and conn.is_connected():
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT VERSION()")
            version = cursor.fetchone()
            print(f"✅ Conexión exitosa a MySQL")
            print(f"📊 Versión del servidor: {version[0]}")
            cursor.execute("SELECT DATABASE()")
            db = cursor.fetchone()
            print(f"🗄️ Base de datos actual: {db[0]}")
            return True
        except Error as e:
            print(f"❌ Error en test de conexión: {e}")
            return False
        finally:
            cursor.close()
            conn.close()
    else:
        print("❌ No se pudo establecer conexión")
        return False
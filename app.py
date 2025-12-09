from flask import Flask, render_template, request, redirect, url_for, flash
from db import conectar

app = Flask(__name__)
app.secret_key = "1234567890abcdef"

# ---------------------------
# TIPOS DE CLIENTE
# ---------------------------

@app.route("/tipos")
def tipos_listado():
    con = conectar()
    cursor = con.cursor(dictionary=True)
    cursor.execute("SELECT codigo, descripcion FROM tipos_cliente ORDER BY codigo")
    tipos = cursor.fetchall()
    con.close()
    return render_template("tipos_listado.html", titulo="Tipos de Cliente", tipos=[(t['codigo'], t['descripcion']) for t in tipos])


@app.route("/tipos/nuevo", methods=["GET", "POST"])
def tipos_nuevo():
    if request.method == "POST":
        codigo = request.form["codigo"].strip()
        descripcion = request.form["descripcion"].strip()
        if not codigo or not descripcion:
            flash("Código y descripción son obligatorios.", "danger")
            return redirect(url_for("tipos_nuevo"))

        con = conectar()
        cursor = con.cursor()
        try:
            cursor.execute("INSERT INTO tipos_cliente (codigo, descripcion) VALUES (%s, %s)", (codigo, descripcion))
            con.commit()
            flash("Tipo de cliente agregado.", "success")
        except Exception as e:
            con.rollback()
            flash(f"Error al agregar tipo: {e}", "danger")
        finally:
            con.close()
        return redirect(url_for("tipos_listado"))

    return render_template("tipos_nuevo.html", titulo="Nuevo Tipo de Cliente")


# ---------------------------
# CLIENTES
# ---------------------------

@app.route("/clientes/nuevo", methods=["GET", "POST"])
def clientes_nuevo():
    if request.method == "POST":
        nombre = request.form["nombre"].strip()
        tipo_cliente = request.form["tipo_cliente"]
        con = conectar()
        cursor = con.cursor()
        try:
            cursor.execute("INSERT INTO clientes (nombre, tipo_cliente) VALUES (%s, %s)", (nombre, tipo_cliente))
            con.commit()
            flash("Cliente agregado.", "success")
        except Exception as e:
            con.rollback()
            flash(f"Error al agregar cliente: {e}", "danger")
        finally:
            con.close()
        return redirect(url_for("documentos_listado"))
    # GET
    tipos = obtener_tipos()
    return render_template("clientes_nuevo.html", titulo="Nuevo Cliente", tipos=tipos)

@app.route("/clientes")
def clientes_listado():
    con = conectar()
    cursor = con.cursor(dictionary=True)
    cursor.execute("SELECT id, nombre, tipo_cliente FROM clientes ORDER BY id")
    clientes = cursor.fetchall()
    con.close()
    return render_template("clientes_listado.html", titulo="Listado de Clientes", clientes=clientes)



# ---------------------------
# DOCUMENTOS (facturas/abonos)
# ---------------------------

@app.route("/documentos")
def documentos_listado():
    con = conectar()
    cursor = con.cursor(dictionary=True)
    cursor.execute("""
        SELECT dv.id, dv.id_cliente, c.nombre AS nombre, dv.tipo_doc, dv.total, dv.tipo_cliente, dv.estado
        FROM documentos_venta dv
        LEFT JOIN clientes c ON dv.id_cliente = c.id
        ORDER BY dv.id
    """)
    docs = cursor.fetchall()
    con.close()
    # Jinja acepta dicts; plantilla espera .id etc. convertimos a lista de objetos tipo dict (queda igual)
    return render_template("documentos_listado.html", titulo="Documentos de Venta", docs=docs)


@app.route("/documentos/nuevo", methods=["GET", "POST"])
def documentos_nuevo():
    if request.method == "POST":
        id_cliente = request.form["id_cliente"]
        tipo_doc = request.form["tipo_doc"]
        try:
            total = float(request.form["total"])
        except:
            total = 0.0

        con = conectar()
        cursor = con.cursor()
        try:
            # recuperar tipo del cliente (se copia)
            cursor.execute("SELECT tipo_cliente FROM clientes WHERE id=%s", (id_cliente,))
            fila = cursor.fetchone()
            tipo_cliente = fila[0] if fila and fila[0] else None

            cursor.execute("""
                INSERT INTO documentos_venta (id_cliente, tipo_cliente, tipo_doc, total, fecha, estado)
                VALUES (%s, %s, %s, %s, CURDATE(), 'pendiente')
            """, (id_cliente, tipo_cliente, tipo_doc, total))
            con.commit()
            flash("Documento creado.", "success")
        except Exception as e:
            con.rollback()
            flash(f"Error al crear documento: {e}", "danger")
        finally:
            con.close()
        return redirect(url_for("documentos_listado"))

    # GET
    con = conectar()
    cursor = con.cursor(dictionary=True)
    cursor.execute("SELECT id, nombre, tipo_cliente FROM clientes ORDER BY id")
    clientes = cursor.fetchall()
    con.close()
    return render_template("documentos_nuevo.html", titulo="Nuevo Documento", clientes=[(c['id'], c['nombre'], c['tipo_cliente']) for c in clientes])


@app.route("/documentos/modificar/<int:id>", methods=["GET", "POST"])
def documentos_modificar(id):
    con = conectar()
    cursor = con.cursor(dictionary=True)
    if request.method == "POST":
        nuevo_tipo = request.form["tipo_cliente"]
        try:
            cursor.execute("UPDATE documentos_venta SET tipo_cliente=%s WHERE id=%s", (nuevo_tipo, id))
            con.commit()
            flash("Tipo de cliente modificado en documento.", "success")
        except Exception as e:
            con.rollback()
            flash(f"Error al modificar: {e}", "danger")
        finally:
            con.close()
        return redirect(url_for("documentos_listado"))

    cursor.execute("SELECT id, id_cliente, tipo_cliente FROM documentos_venta WHERE id=%s", (id,))
    doc = cursor.fetchone()
    con.close()
    if not doc:
        flash("Documento no encontrado.", "warning")
        return redirect(url_for("documentos_listado"))
    tipos = obtener_tipos()
    return render_template("documentos_listado.html", titulo="Modificar Documento", doc=doc, tipos=tipos)


@app.route("/documentos/registrar/<int:id>")
def documentos_registrar(id):
    con = conectar()
    cursor = con.cursor(dictionary=True)
    try:
        cursor.execute("SELECT tipo_cliente, total, estado FROM documentos_venta WHERE id=%s", (id,))
        fila = cursor.fetchone()
        if not fila:
            flash("Documento no encontrado.", "warning")
            return redirect(url_for("documentos_listado"))

        if fila['estado'] == 'registrado':
            flash("Documento ya registrado.", "info")
            return redirect(url_for("documentos_listado"))

        tipo_cliente = fila['tipo_cliente']
        total = fila['total']

        cursor.execute("""
            INSERT INTO movimientos_cliente (id_documento, tipo_cliente, importe_pendiente, fecha)
            VALUES (%s, %s, %s, CURDATE())
        """, (id, tipo_cliente, total))

        cursor.execute("UPDATE documentos_venta SET estado='registrado' WHERE id=%s", (id,))
        con.commit()
        flash("Documento registrado y movimiento creado.", "success")
    except Exception as e:
        con.rollback()
        flash(f"Error al registrar documento: {e}", "danger")
    finally:
        con.close()
    return redirect(url_for("documentos_listado"))


# ---------------------------
# MOVIMIENTOS
# ---------------------------

@app.route("/movimientos")
def movimientos_listado():
    con = conectar()
    cursor = con.cursor(dictionary=True)
    cursor.execute("""
        SELECT m.id, m.id_documento, m.tipo_cliente, m.importe_pendiente
        FROM movimientos_cliente m
        ORDER BY m.id
    """)
    movs = cursor.fetchall()
    con.close()
    # plantilla espera lista de tuplas o dicts; usamos dicts
    return render_template("movimientos_listado.html", titulo="Movimientos", movs=[{'id':m['id'], 'id_documento':m['id_documento'], 'tipo_cliente':m['tipo_cliente'], 'importe':m['importe_pendiente']} for m in movs])


@app.route("/movimientos/editar/<int:id>", methods=["GET", "POST"])
def movimientos_editar(id):
    con = conectar()
    cursor = con.cursor(dictionary=True)
    if request.method == "POST":
        nuevo_tipo = request.form["tipo_cliente"]
        try:
            cursor.execute("UPDATE movimientos_cliente SET tipo_cliente=%s WHERE id=%s", (nuevo_tipo, id))
            con.commit()
            flash("Tipo de cliente modificado en movimiento.", "success")
        except Exception as e:
            con.rollback()
            flash(f"Error al modificar movimiento: {e}", "danger")
        finally:
            con.close()
        return redirect(url_for("movimientos_listado"))

    cursor.execute("SELECT id, id_documento, tipo_cliente, importe_pendiente FROM movimientos_cliente WHERE id=%s", (id,))
    mov = cursor.fetchone()
    con.close()
    if not mov:
        flash("Movimiento no encontrado.", "warning")
        return redirect(url_for("movimientos_listado"))
    tipos = obtener_tipos()
    # reusar plantilla de listado pero podrías crear una específica; aquí retornamos la edición simple
    return render_template("movimientos_listado.html", titulo="Editar Movimiento", movs=[{'id':mov['id'], 'id_documento':mov['id_documento'], 'tipo_cliente':mov['tipo_cliente'], 'importe':mov['importe_pendiente']}], tipos=tipos)


# ---------------------------
# RESUMEN PENDIENTE POR TIPO
# ---------------------------

@app.route("/")
@app.route("/resumen")
def resumen():
    con = conectar()
    cursor = con.cursor()
    cursor.execute("""
        SELECT tipo_cliente, COALESCE(SUM(importe_pendiente),0) AS total
        FROM movimientos_cliente
        GROUP BY tipo_cliente
        ORDER BY tipo_cliente
    """)
    datos = cursor.fetchall()
    con.close()
    # datos es lista de tuplas (tipo, total)
    return render_template("resumen.html", titulo="Resumen", resumen=datos)


# ---------------------------
# FUNCIONES AUXILIARES
# ---------------------------
def obtener_tipos():
    con = conectar()
    cursor = con.cursor()
    cursor.execute("SELECT codigo, descripcion FROM tipos_cliente ORDER BY codigo")
    filas = cursor.fetchall()
    con.close()
    # devolver lista de tuplas (codigo, descripcion)
    return [(f[0], f[1]) for f in filas]


# ---------------------------
# INICIO
# ---------------------------
if __name__ == "__main__":
    app.run(debug=True)

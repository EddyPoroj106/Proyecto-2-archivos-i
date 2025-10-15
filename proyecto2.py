import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import json
import os
import datetime
from pathlib import Path

class SistemaFAT:
    def __init__(self):
        self.archivo_fat = "tabla_fat.json"
        self.directorio_bloques = "bloques/"
        self.usuario_actual = "admin"
        self.cargar_fat()
        
    def cargar_fat(self):
        if os.path.exists(self.archivo_fat):
            with open(self.archivo_fat, 'r') as f:
                self.tabla_fat = json.load(f)
        else:
            self.tabla_fat = []
            
    def guardar_fat(self):
        with open(self.archivo_fat, 'w') as f:
            json.dump(self.tabla_fat, f, indent=4)
            
    def crear_bloque(self, datos, siguiente=None, eof=True):
        os.makedirs(self.directorio_bloques, exist_ok=True)
        nombre_bloque = f"bloque_{datetime.datetime.now().strftime('%Y%m%d%H%M%S%f')}.json"
        ruta_bloque = os.path.join(self.directorio_bloques, nombre_bloque)
        
        bloque = {
            "datos": datos,
            "siguiente_archivo": siguiente,
            "eof": eof
        }
        
        with open(ruta_bloque, 'w') as f:
            json.dump(bloque, f, indent=4)
            
        return ruta_bloque
    
    def crear_archivo(self, nombre, contenido, permisos=None):
        if any(archivo["nombre"] == nombre and not archivo["en_papelera"] for archivo in self.tabla_fat):
            return False, "El archivo ya existe"
            
        bloques = [contenido[i:i+20] for i in range(0, len(contenido), 20)]
        rutas_bloques = []
        
        for i, bloque_datos in enumerate(bloques):
            eof = (i == len(bloques) - 1)
            ruta_bloque = self.crear_bloque(bloque_datos, None, eof)
            rutas_bloques.append(ruta_bloque)
        
        for i, ruta in enumerate(rutas_bloques):
            if i < len(rutas_bloques) - 1:
                with open(ruta, 'r') as f:
                    bloque_data = json.load(f)
                bloque_data["siguiente_archivo"] = rutas_bloques[i+1]
                with open(ruta, 'w') as f:
                    json.dump(bloque_data, f, indent=4)
        
        entrada_fat = {
            "nombre": nombre,
            "ruta_bloque_inicial": rutas_bloques[0] if rutas_bloques else None,
            "en_papelera": False,
            "total_caracteres": len(contenido),
            "fecha_creacion": datetime.datetime.now().isoformat(),
            "fecha_modificacion": datetime.datetime.now().isoformat(),
            "fecha_eliminacion": None,
            "owner": self.usuario_actual,
            "permisos": permisos or {"lectura": [self.usuario_actual], "escritura": [self.usuario_actual]}
        }
        
        self.tabla_fat.append(entrada_fat)
        self.guardar_fat()
        return True, "Archivo creado exitosamente"
    
    def listar_archivos(self):
        return [archivo for archivo in self.tabla_fat if not archivo["en_papelera"]]
    
    def listar_papelera(self):
        return [archivo for archivo in self.tabla_fat if archivo["en_papelera"]]
    
    def leer_contenido_completo(self, ruta_bloque_inicial):
        contenido = ""
        ruta_actual = ruta_bloque_inicial
        
        while ruta_actual and os.path.exists(ruta_actual):
            try:
                with open(ruta_actual, 'r') as f:
                    bloque = json.load(f)
                contenido += bloque["datos"]
                ruta_actual = bloque["siguiente_archivo"] if not bloque["eof"] else None
            except:
                break
            
        return contenido
    
    def abrir_archivo(self, nombre):
        for archivo in self.tabla_fat:
            if archivo["nombre"] == nombre and not archivo["en_papelera"]:
                if self.usuario_actual not in archivo["permisos"]["lectura"] and self.usuario_actual != archivo["owner"]:
                    return None, "Error: Sin permisos de lectura"
                
                contenido = self.leer_contenido_completo(archivo["ruta_bloque_inicial"])
                return archivo, contenido
        return None, "Error: Archivo no encontrado"
    
    def modificar_archivo(self, nombre, nuevo_contenido):
        for archivo in self.tabla_fat:
            if archivo["nombre"] == nombre and not archivo["en_papelera"]:
                if self.usuario_actual not in archivo["permisos"]["escritura"] and self.usuario_actual != archivo["owner"]:
                    return "Error: Sin permisos de escritura"
                
                self.eliminar_bloques(archivo["ruta_bloque_inicial"])
                
                bloques = [nuevo_contenido[i:i+20] for i in range(0, len(nuevo_contenido), 20)]
                rutas_bloques = []
                
                for i, bloque_datos in enumerate(bloques):
                    eof = (i == len(bloques) - 1)
                    ruta_bloque = self.crear_bloque(bloque_datos, None, eof)
                    rutas_bloques.append(ruta_bloque)
                
                for i, ruta in enumerate(rutas_bloques):
                    if i < len(rutas_bloques) - 1:
                        with open(ruta, 'r') as f:
                            bloque_data = json.load(f)
                        bloque_data["siguiente_archivo"] = rutas_bloques[i+1]
                        with open(ruta, 'w') as f:
                            json.dump(bloque_data, f, indent=4)
                
                archivo["ruta_bloque_inicial"] = rutas_bloques[0] if rutas_bloques else None
                archivo["total_caracteres"] = len(nuevo_contenido)
                archivo["fecha_modificacion"] = datetime.datetime.now().isoformat()
                
                self.guardar_fat()
                return "Archivo modificado exitosamente"
        return "Error: Archivo no encontrado"
    
    def eliminar_bloques(self, ruta_bloque_inicial):
        ruta_actual = ruta_bloque_inicial
        while ruta_actual and os.path.exists(ruta_actual):
            try:
                with open(ruta_actual, 'r') as f:
                    bloque = json.load(f)
                siguiente = bloque["siguiente_archivo"]
                if os.path.exists(ruta_actual):
                    os.remove(ruta_actual)
                ruta_actual = siguiente if not bloque["eof"] else None
            except:
                break
    
    def eliminar_archivo(self, nombre):
        for archivo in self.tabla_fat:
            if archivo["nombre"] == nombre and not archivo["en_papelera"]:
                archivo["en_papelera"] = True
                archivo["fecha_eliminacion"] = datetime.datetime.now().isoformat()
                self.guardar_fat()
                return "Archivo movido a papelera"
        return "Error: Archivo no encontrado"
    
    def recuperar_archivo(self, nombre):
        for archivo in self.tabla_fat:
            if archivo["nombre"] == nombre and archivo["en_papelera"]:
                archivo["en_papelera"] = False
                archivo["fecha_eliminacion"] = None
                self.guardar_fat()
                return "Archivo recuperado de papelera"
        return "Error: Archivo no encontrado en papelera"
    
    def asignar_permisos(self, nombre_archivo, usuario, permiso_lectura=False, permiso_escritura=False):
        for archivo in self.tabla_fat:
            if archivo["nombre"] == nombre_archivo:
                if self.usuario_actual != archivo["owner"]:
                    return "Error: Solo el owner puede asignar permisos"
                
                if permiso_lectura:
                    if usuario not in archivo["permisos"]["lectura"]:
                        archivo["permisos"]["lectura"].append(usuario)
                else:
                    if usuario in archivo["permisos"]["lectura"]:
                        archivo["permisos"]["lectura"].remove(usuario)
                
                if permiso_escritura:
                    if usuario not in archivo["permisos"]["escritura"]:
                        archivo["permisos"]["escritura"].append(usuario)
                else:
                    if usuario in archivo["permisos"]["escritura"]:
                        archivo["permisos"]["escritura"].remove(usuario)
                
                self.guardar_fat()
                return "Permisos actualizados"
        return "Error: Archivo no encontrado"
    
    def cambiar_usuario(self, nuevo_usuario):
        self.usuario_actual = nuevo_usuario
        return f"Usuario cambiado a: {nuevo_usuario}"

class InterfazFAT:
    def __init__(self, root):
        self.root = root
        self.root.title("Sistema de Archivos FAT")
        self.root.geometry("800x600")
        
        self.sistema = SistemaFAT()
        
        self.crear_interfaz()
        self.actualizar_listas()
        
    def crear_interfaz(self):
        # Frame principal
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configurar grid
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # Usuario actual
        ttk.Label(main_frame, text=f"Usuario: {self.sistema.usuario_actual}", 
                 font=('Arial', 10, 'bold')).grid(row=0, column=0, sticky=tk.W, pady=5)
        
        # Botones principales
        btn_frame = ttk.Frame(main_frame)
        btn_frame.grid(row=1, column=0, sticky=(tk.N, tk.S), padx=(0, 10))
        
        ttk.Button(btn_frame, text="Crear Archivo", 
                  command=self.crear_archivo).pack(fill=tk.X, pady=2)
        ttk.Button(btn_frame, text="Abrir Archivo", 
                  command=self.abrir_archivo).pack(fill=tk.X, pady=2)
        ttk.Button(btn_frame, text="Modificar Archivo", 
                  command=self.modificar_archivo).pack(fill=tk.X, pady=2)
        ttk.Button(btn_frame, text="Eliminar Archivo", 
                  command=self.eliminar_archivo).pack(fill=tk.X, pady=2)
        ttk.Button(btn_frame, text="Asignar Permisos", 
                  command=self.asignar_permisos).pack(fill=tk.X, pady=2)
        ttk.Button(btn_frame, text="Cambiar Usuario", 
                  command=self.cambiar_usuario).pack(fill=tk.X, pady=2)
        
        # Notebook para pestañas
        notebook = ttk.Notebook(main_frame)
        notebook.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Pestaña de archivos
        files_frame = ttk.Frame(notebook, padding="5")
        notebook.add(files_frame, text="Archivos")
        
        # Lista de archivos
        ttk.Label(files_frame, text="Archivos Disponibles:").grid(row=0, column=0, sticky=tk.W)
        self.lista_archivos = tk.Listbox(files_frame, height=15)
        self.lista_archivos.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        # Scrollbar para lista
        scrollbar = ttk.Scrollbar(files_frame, orient=tk.VERTICAL, command=self.lista_archivos.yview)
        scrollbar.grid(row=1, column=1, sticky=(tk.N, tk.S))
        self.lista_archivos.configure(yscrollcommand=scrollbar.set)
        
        # Pestaña de papelera
        trash_frame = ttk.Frame(notebook, padding="5")
        notebook.add(trash_frame, text="Papelera")
        
        ttk.Label(trash_frame, text="Archivos en Papelera:").grid(row=0, column=0, sticky=tk.W)
        self.lista_papelera = tk.Listbox(trash_frame, height=15)
        self.lista_papelera.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        ttk.Button(trash_frame, text="Recuperar Archivo", 
                  command=self.recuperar_archivo).grid(row=2, column=0, pady=5)
        
        # Área de información
        info_frame = ttk.LabelFrame(main_frame, text="Información del Archivo", padding="5")
        info_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        info_frame.columnconfigure(0, weight=1)
        
        self.texto_info = scrolledtext.ScrolledText(info_frame, height=8, wrap=tk.WORD)
        self.texto_info.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configurar pesos
        files_frame.columnconfigure(0, weight=1)
        files_frame.rowconfigure(1, weight=1)
        trash_frame.columnconfigure(0, weight=1)
        trash_frame.rowconfigure(1, weight=1)
        
    def actualizar_listas(self):
        # Actualizar lista de archivos
        self.lista_archivos.delete(0, tk.END)
        archivos = self.sistema.listar_archivos()
        for archivo in archivos:
            self.lista_archivos.insert(tk.END, f"{archivo['nombre']} ({archivo['total_caracteres']} chars)")
        
        # Actualizar papelera
        self.lista_papelera.delete(0, tk.END)
        papelera = self.sistema.listar_papelera()
        for archivo in papelera:
            self.lista_papelera.insert(tk.END, archivo['nombre'])
    
    def mostrar_info(self, texto):
        self.texto_info.delete(1.0, tk.END)
        self.texto_info.insert(1.0, texto)
    
    def crear_archivo(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Crear Archivo")
        dialog.geometry("400x300")
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text="Nombre del archivo:").pack(pady=5)
        nombre_entry = ttk.Entry(dialog, width=40)
        nombre_entry.pack(pady=5)
        
        ttk.Label(dialog, text="Contenido:").pack(pady=5)
        contenido_text = scrolledtext.ScrolledText(dialog, height=8, width=40)
        contenido_text.pack(pady=5, fill=tk.BOTH, expand=True)
        
        def guardar():
            nombre = nombre_entry.get().strip()
            contenido = contenido_text.get(1.0, tk.END).strip()
            
            if not nombre:
                messagebox.showerror("Error", "El nombre del archivo es requerido")
                return
            
            if not contenido:
                messagebox.showerror("Error", "El contenido del archivo es requerido")
                return
            
            success, mensaje = self.sistema.crear_archivo(nombre, contenido)
            if success:
                messagebox.showinfo("Éxito", mensaje)
                self.actualizar_listas()
                dialog.destroy()
            else:
                messagebox.showerror("Error", mensaje)
        
        ttk.Button(dialog, text="Crear", command=guardar).pack(pady=10)
        nombre_entry.focus()
    
    def abrir_archivo(self):
        seleccion = self.lista_archivos.curselection()
        if not seleccion:
            messagebox.showwarning("Advertencia", "Seleccione un archivo de la lista")
            return
        
        nombre = self.lista_archivos.get(seleccion[0]).split(" ")[0]
        archivo, contenido = self.sistema.abrir_archivo(nombre)
        
        if archivo:
            info_text = f"Nombre: {archivo['nombre']}\n"
            info_text += f"Owner: {archivo['owner']}\n"
            info_text += f"Tamaño: {archivo['total_caracteres']} caracteres\n"
            info_text += f"Creado: {archivo['fecha_creacion']}\n"
            info_text += f"Modificado: {archivo['fecha_modificacion']}\n"
            info_text += f"Permisos lectura: {', '.join(archivo['permisos']['lectura'])}\n"
            info_text += f"Permisos escritura: {', '.join(archivo['permisos']['escritura'])}\n"
            info_text += f"\nContenido:\n{contenido}"
            
            self.mostrar_info(info_text)
        else:
            messagebox.showerror("Error", contenido)
    
    def modificar_archivo(self):
        seleccion = self.lista_archivos.curselection()
        if not seleccion:
            messagebox.showwarning("Advertencia", "Seleccione un archivo de la lista")
            return
        
        nombre = self.lista_archivos.get(seleccion[0]).split(" ")[0]
        archivo, contenido_actual = self.sistema.abrir_archivo(nombre)
        
        if not archivo:
            messagebox.showerror("Error", contenido_actual)
            return
        
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Modificar {nombre}")
        dialog.geometry("500x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text="Contenido actual:").pack(pady=5)
        contenido_text = scrolledtext.ScrolledText(dialog, height=12, width=60)
        contenido_text.pack(pady=5, fill=tk.BOTH, expand=True)
        contenido_text.insert(1.0, contenido_actual)
        
        def guardar():
            nuevo_contenido = contenido_text.get(1.0, tk.END).strip()
            resultado = self.sistema.modificar_archivo(nombre, nuevo_contenido)
            messagebox.showinfo("Resultado", resultado)
            self.actualizar_listas()
            dialog.destroy()
        
        ttk.Button(dialog, text="Guardar Cambios", command=guardar).pack(pady=10)
    
    def eliminar_archivo(self):
        seleccion = self.lista_archivos.curselection()
        if not seleccion:
            messagebox.showwarning("Advertencia", "Seleccione un archivo de la lista")
            return
        
        nombre = self.lista_archivos.get(seleccion[0]).split(" ")[0]
        if messagebox.askyesno("Confirmar", f"¿Eliminar el archivo '{nombre}'?"):
            resultado = self.sistema.eliminar_archivo(nombre)
            messagebox.showinfo("Resultado", resultado)
            self.actualizar_listas()
    
    def recuperar_archivo(self):
        seleccion = self.lista_papelera.curselection()
        if not seleccion:
            messagebox.showwarning("Advertencia", "Seleccione un archivo de la papelera")
            return
        
        nombre = self.lista_papelera.get(seleccion[0])
        resultado = self.sistema.recuperar_archivo(nombre)
        messagebox.showinfo("Resultado", resultado)
        self.actualizar_listas()
    
    def asignar_permisos(self):
        seleccion = self.lista_archivos.curselection()
        if not seleccion:
            messagebox.showwarning("Advertencia", "Seleccione un archivo de la lista")
            return
        
        nombre = self.lista_archivos.get(seleccion[0]).split(" ")[0]
        
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Permisos - {nombre}")
        dialog.geometry("300x200")
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text="Usuario:").pack(pady=5)
        usuario_entry = ttk.Entry(dialog, width=30)
        usuario_entry.pack(pady=5)
        
        lectura_var = tk.BooleanVar()
        escritura_var = tk.BooleanVar()
        
        ttk.Checkbutton(dialog, text="Permiso de lectura", 
                       variable=lectura_var).pack(pady=2)
        ttk.Checkbutton(dialog, text="Permiso de escritura", 
                       variable=escritura_var).pack(pady=2)
        
        def aplicar():
            usuario = usuario_entry.get().strip()
            if not usuario:
                messagebox.showerror("Error", "Ingrese un nombre de usuario")
                return
            
            resultado = self.sistema.asignar_permisos(
                nombre, usuario, lectura_var.get(), escritura_var.get()
            )
            messagebox.showinfo("Resultado", resultado)
            dialog.destroy()
        
        ttk.Button(dialog, text="Aplicar", command=aplicar).pack(pady=10)
        usuario_entry.focus()
    
    def cambiar_usuario(self):
        nuevo_usuario = tk.simpledialog.askstring(
            "Cambiar Usuario", 
            "Nuevo nombre de usuario:",
            initialvalue=self.sistema.usuario_actual
        )
        
        if nuevo_usuario:
            resultado = self.sistema.cambiar_usuario(nuevo_usuario)
            messagebox.showinfo("Usuario", resultado)
            # Actualizar etiqueta de usuario en la interfaz
            for widget in self.root.winfo_children():
                if isinstance(widget, ttk.Frame):
                    for child in widget.winfo_children():
                        if isinstance(child, ttk.Label) and "Usuario:" in child.cget("text"):
                            child.config(text=f"Usuario: {nuevo_usuario}")

if __name__ == "__main__":
    root = tk.Tk()
    app = InterfazFAT(root)
    root.mainloop()
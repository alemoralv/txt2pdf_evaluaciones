# latex_evaluaciones

Convierte evaluaciones de agentes (archivos de texto) en un documento PDF profesional con formato LaTeX.

## Requisitos

- Python 3.x
- Dependencia: `requests`

```bash
pip install requests
```

- Conexión a internet (el script usa la API [latex.ytotech.com](https://latex.ytotech.com/builds/sync) para compilar LaTeX a PDF)

## Estructura del proyecto

```
latex_evaluaciones/
├── txt2latex.py          # Script principal
├── evaluaciones.txt      # Obligatorio: datos de la evaluación
├── instrucciones.txt     # Obligatorio: instrucciones del sistema del agente
├── evaluacion.tex        # Generado automáticamente
└── output/               # Carpeta creada automáticamente
    └── {Agente}_{Evaluador}_evaluaciones.pdf
```

## Formato de evaluaciones.txt

El archivo debe contener:

1. **Encabezado** con los siguientes campos (en cualquier orden):
   - `Evaluador:` — nombre de quien realiza la evaluación
   - `Agente:` — nombre del agente evaluado
   - `Modelo:` — modelo usado (ej. GPT-5 Chat)
   - `Conocimiento:` — base de conocimiento utilizada
   - `Búsqueda Web:` — sí/no
   - `Conocimiento General:` — sí/no
   - `Orquestación:` — valor
   - `Herramientas:` — valor

2. **Conversación** — turnos alternados con:
   - `U:` al inicio de línea para mensajes del Usuario
   - `A:` al inicio de línea para respuestas del Agente

Ejemplo:

```
Evaluador: Juan Pérez

Agente: Helpdesk (Carbotizado)

Modelo: GPT-5 Chat

Conocimiento: Catálogo Actividad PRO

Búsqueda Web: no

Conocimiento General: no

Orquestación: no

Herramientas: no


U: ¿Cómo puedo resetear mi contraseña?

A: Para restablecer tu contraseña, ingresa a Okta...
```

## Formato de instrucciones.txt

Texto libre con las instrucciones del sistema del agente. Este contenido se incluye en la sección "Configuración del Agente" del reporte PDF en fuente reducida (`\footnotesize`) e itálica. Se separa en un minipage por párrafo (doble salto de línea), lo que permite que instrucciones largas fluyan a lo largo de varias páginas.

### Caracteres especiales

El script escapa automáticamente los caracteres especiales de LaTeX y convierte algunos caracteres Unicode frecuentes:

| Carácter | Conversión LaTeX |
|----------|-----------------|
| `→` | `$\rightarrow$` |
| `—` | `---` (em-dash) |
| `·` | `\textperiodcentered` |
| `✅` | `$\checkmark$` |
| `❌` | `$\times$` |
| Comillas tipográficas (`""''`) | Comillas LaTeX |

## Uso

```bash
# Desde la carpeta del proyecto
python txt2latex.py

# Especificando otra carpeta
python txt2latex.py ruta/a/otra/carpeta
```

## Formato del PDF

- **Instrucciones del sistema** — se muestran en fuente reducida e itálica, sin caja, permitiendo extensión a múltiples páginas.
- **Conversación** — cada par Usuario-Agente se separa con una línea horizontal negra para facilitar la lectura.
- **Cajas de conversación** — los mensajes del usuario se muestran en cajas azules y los del agente en cajas doradas.

## Salida

- **evaluacion.tex** — archivo LaTeX generado en la carpeta del proyecto (útil para depuración)
- **output/{AGENTE}_{EVALUADOR}_evaluaciones.pdf** — PDF final. Los nombres se sanitizan (acentos eliminados, espacios reemplazados por guiones bajos)

## Ejemplo de salida en consola

```
[OK] Archivo .tex generado: .\evaluacion.tex
  Compilando PDF via ytotech ...
[OK] PDF generado: .\output\Helpdesk_Carbotizado_Alejandro_Morera_Alvarez_evaluaciones.pdf
  Evaluador : Alejandro Morera Alvarez
  Agente    : Helpdesk (Carbotizado)
  Modelo    : GPT-5 Chat
  Turnos    : 56
```

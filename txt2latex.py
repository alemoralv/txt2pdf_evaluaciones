#!/usr/bin/env python3
"""
txt2latex.py
============
Convierte evaluaciones.txt + instrucciones.txt en un documento LaTeX.

Uso:
    python txt2latex.py [carpeta_del_proyecto]

  - carpeta_del_proyecto  (default: directorio actual)
      Debe contener evaluaciones.txt e instrucciones.txt

Genera los archivos .tex y .pdf en la subcarpeta output/.
"""

import re
import sys
import os
import unicodedata
from datetime import datetime

import requests


# ──────────────────────────────────────────────────────────────────────
# 1. PARSEO DEL TXT
# ──────────────────────────────────────────────────────────────────────

def parse_txt(project_dir: str) -> dict:
    """Lee evaluaciones.txt e instrucciones.txt del proyecto y devuelve un dict."""
    eval_path = os.path.join(project_dir, "evaluaciones.txt")
    instr_path = os.path.join(project_dir, "instrucciones.txt")

    with open(eval_path, "r", encoding="utf-8") as f:
        raw = f.read()

    # Leer instrucciones desde archivo separado
    with open(instr_path, "r", encoding="utf-8") as f:
        instrucciones = f.read().strip()

    data = {
        "evaluador": "",
        "agente": "",
        "modelo": "",
        "instrucciones": instrucciones,
        "conocimiento": "",
        "busqueda_web": "",
        "conocimiento_general": "",
        "orquestacion": "",
        "herramientas": "",
        "conversacion": [],  # lista de (rol, texto)
    }

    # ── Campos clave-valor del encabezado ──
    header_keys = [
        ("evaluador",           r"[Ee]valuador[:\s]"),
        ("agente",              r"[Aa]gente[:\s]"),
        ("modelo",              r"[Mm]odelo[:\s]"),
        ("conocimiento",        r"[Cc]onocimiento[:\s]"),
        ("busqueda_web",        r"[Bb][úu]squeda\s+[Ww]eb[:\s]"),
        ("conocimiento_general",r"[Cc]onocimiento\s+[Gg]eneral[:\s]"),
        ("orquestacion",        r"[Oo]rquestaci[óo]n[:\s]"),
        ("herramientas",        r"[Hh]erramientas[:\s]"),
    ]

    # Construir lista de posiciones de cada campo
    positions = []
    for key, pattern in header_keys:
        m = re.search(pattern, raw)
        if m:
            positions.append((m.start(), m.end(), key))

    # También buscar dónde inicia la conversación (primer "U:")
    m_conv = re.search(r"(?m)^U\s*:", raw)
    conv_start = m_conv.start() if m_conv else len(raw)

    positions.sort(key=lambda x: x[0])

    # Extraer el valor de cada campo (desde el fin del match hasta
    # el inicio del siguiente campo o el inicio de la conversación)
    for i, (start, end, key) in enumerate(positions):
        if i + 1 < len(positions):
            next_start = positions[i + 1][0]
        else:
            next_start = conv_start
        value = raw[end:next_start].strip()
        # Limpiar saltos de línea internos (mantener párrafos)
        value = re.sub(r"\n{3,}", "\n\n", value)
        data[key] = value

    # ── Conversación U: / A: ──
    conv_raw = raw[conv_start:]
    # Separar en turnos: capturamos "U:" o "A:" al inicio de línea
    turns = re.split(r"(?m)^([UA])\s*:\s*", conv_raw)
    # turns[0] es lo que hay antes del primer match (normalmente vacío)
    i = 1
    while i < len(turns) - 1:
        role = turns[i].strip()
        text = turns[i + 1].strip()
        if role and text:
            data["conversacion"].append((role, text))
        i += 2

    return data


# ──────────────────────────────────────────────────────────────────────
# 2. UTILIDADES LaTeX
# ──────────────────────────────────────────────────────────────────────

def escape_latex(text: str) -> str:
    """Escapa caracteres especiales de LaTeX."""
    # Orden importa: backslash primero
    replacements = [
        ("\\", r"\textbackslash{}"),
        ("&",  r"\&"),
        ("%",  r"\%"),
        ("$",  r"\$"),
        ("#",  r"\#"),
        ("_",  r"\_"),
        ("{",  r"\{"),
        ("}",  r"\}"),
        ("~",  r"\textasciitilde{}"),
        ("^",  r"\textasciicircum{}"),
        ("→",  r"$\rightarrow$"),
        ("—",  r"---"),
        ("·",  r"{\textperiodcentered}"),
        ("\u200b", ""),
        ("\u00a0", "~"),
        ("\u201c", "``"),
        ("\u201d", "''"),
        ("\u2018", "`"),
        ("\u2019", "'"),
        ("✅",     r"$\checkmark$"),
        ("❌",     r"$\times$"),
        ("⚠",      r"$\triangle$"),
    ]
    for old, new in replacements:
        text = text.replace(old, new)
    return text


def enabled_or_disabled(value: str) -> str:
    """Devuelve 'habilitada' o 'deshabilitada' según el valor."""
    val = value.strip().lower()
    if val in ("sí", "si", "s", "yes", "habilitada", "habilitado",
               "activada", "activado", "on", "true", "1"):
        return "habilitada"
    return "deshabilitada"


def format_conversation_block(conversacion: list[tuple[str, str]]) -> str:
    """Genera el LaTeX para la sección de conversación."""
    lines = []
    question_num = 0
    for i, (role, text) in enumerate(conversacion):
        safe = escape_latex(text)
        safe = safe.replace("\n\n", r"\par ")
        safe = safe.replace("\n", " ")

        if role == "U":
            question_num += 1
            separator = ""
            if i > 0:
                separator = (r"""
\vspace{2.5em}""")
            lines.append(separator + r"""
\noindent
\begin{minipage}{\textwidth}
\textcolor{profublue}{\textbf{Usuario (%d):}}\\[4pt]
\fcolorbox{profublue!30}{profublue!3}{%%
  \begin{minipage}{0.95\textwidth}
  \smallskip
  %s
  \smallskip
  \end{minipage}}
\end{minipage}""" % (question_num, safe))
        else:  # A
            lines.append(r"""
\vspace{0.4em}
\noindent
\begin{minipage}{\textwidth}
\textcolor{profugold!80!black}{\textbf{Agente (%d):}}\\[4pt]
\fcolorbox{profugold!40}{profugold!5}{%%
  \begin{minipage}{0.95\textwidth}
  \smallskip
  %s
  \smallskip
  \end{minipage}}
\end{minipage}""" % (question_num, safe))

    return "\n".join(lines)


# ──────────────────────────────────────────────────────────────────────
# 3. GENERACIÓN DEL DOCUMENTO LaTeX
# ──────────────────────────────────────────────────────────────────────

def build_latex(data: dict) -> str:
    today = datetime.now().strftime("%d de %B de %Y")
    # Traducir meses al español
    meses = {
        "January": "enero", "February": "febrero", "March": "marzo",
        "April": "abril", "May": "mayo", "June": "junio",
        "July": "julio", "August": "agosto", "September": "septiembre",
        "October": "octubre", "November": "noviembre", "December": "diciembre",
    }
    for en, es in meses.items():
        today = today.replace(en, es)

    e_name      = escape_latex(data["evaluador"])
    e_agente    = escape_latex(data["agente"])
    e_modelo    = escape_latex(data["modelo"])
    e_instruc_raw = escape_latex(data["instrucciones"])
    e_instruc_raw = e_instruc_raw.replace("\n\n", "\x00BREAK\x00")
    e_instruc_raw = e_instruc_raw.replace("\n", " ")
    instruc_paragraphs = [p.strip() for p in e_instruc_raw.split("\x00BREAK\x00") if p.strip()]
    e_instruc = "\n\\vspace{0.4em}\n".join(
        r"\noindent\begin{minipage}{\textwidth}" + "\n"
        + r"\footnotesize\itshape " + p + "\n"
        + r"\end{minipage}"
        for p in instruc_paragraphs
    )
    e_kbase     = escape_latex(data["conocimiento"])
    e_orq       = escape_latex(data["orquestacion"])
    e_herr      = escape_latex(data["herramientas"])

    busq_web    = enabled_or_disabled(data["busqueda_web"])
    conoc_gen   = enabled_or_disabled(data["conocimiento_general"])

    conv_tex    = format_conversation_block(data["conversacion"])

    latex = r"""\documentclass[11pt, a4paper]{article}
%% Idioma y codificación
\usepackage[utf8]{inputenc}
\usepackage[spanish]{babel}
\usepackage[T1]{fontenc}
\usepackage{amsmath}
%% Tipografía y microajustes
\usepackage{lmodern}
\usepackage{microtype}
\usepackage{helvet}
\renewcommand{\familydefault}{\sfdefault}
%% Gráficos / tablas / color
\usepackage{graphicx}
\usepackage{xcolor}
\usepackage{booktabs}
\usepackage{tabularx}
%% Layout y estilo
\usepackage{geometry}
\usepackage{titlesec}
\usepackage{enumitem}
\usepackage{fancyhdr}
%% Utilidades
\usepackage{csquotes}
\usepackage{pifont}
\usepackage{hyperref}
\usepackage{comment}
\usepackage{url}
%% Párrafos
\setlength{\parindent}{0pt}
\setlength{\parskip}{0.7em}
%% Colores de marca
\definecolor{profublue}{HTML}{004a99}
\definecolor{profugold}{HTML}{ffc20e}
%% Márgenes
\geometry{
    top=3cm,
    bottom=3cm,
    left=2.5cm,
    right=2.5cm,
    headheight=40pt
}
%% Encabezado / pie
\pagestyle{fancy}
\fancyhf{}
\rhead{\textcolor{profublue}{\textbf{Evaluación del agente: """ + e_agente + r""" |  """ + e_name + r""" }}}
\cfoot{\thepage}
\renewcommand{\headrulewidth}{0.5pt}
\renewcommand{\headrule}{\hbox to\headwidth{\color{profugold}\leaders\hrule height \headrulewidth\hfill}}
%% Títulos
\titleformat{\section}
{\color{profublue}\Large\bfseries}
{}{0em}{}
\titleformat{\subsection}
{\color{profublue}\large\bfseries}
{}{0em}{}
\titlespacing*{\section}{0pt}{1.2em}{0.5em}
\titlespacing*{\subsection}{0pt}{0.9em}{0.4em}
%% Listas
\setlistdepth{5}
\renewlist{itemize}{itemize}{5}
\setlist[itemize]{leftmargin=*, topsep=6pt, itemsep=3pt, parsep=2pt, labelsep=0.6em}
\setlist[itemize,1]{label=\textcolor{profugold}{\large\textbullet}}
\setlist[itemize,2]{label=\textcolor{profublue}{\normalsize\textbullet}}
\setlist[itemize,3]{label=\textcolor{profugold}{\small\ding{118}}}
\setlist[itemize,4]{label=\textcolor{profugold}{\tiny\textbullet}}
\setlist[itemize,5]{label=\textcolor{profugold}{\tiny\textbullet}}
\setlist[enumerate]{leftmargin=*, topsep=6pt, itemsep=3pt, parsep=2pt, label=\textcolor{profublue}{\arabic*.}}
%% Links
\hypersetup{
  colorlinks=true,
  linkcolor=profublue,
  urlcolor=profublue,
  citecolor=profublue
}

\begin{document}

%% ═══════════════ PORTADA ═══════════════
\begin{titlepage}
    \centering
    \vspace*{2cm}
    {\fontsize{40}{48}\selectfont\bfseries\textcolor{profublue}{Profuturo}\par}
    \vspace{0.8cm}
    {\color{profugold}\rule{0.4\textwidth}{2pt}\par}
    \vspace{1.2cm}
    {\fontsize{28}{34}\selectfont\bfseries\textcolor{profublue}{Evaluación del Agente:}\par}
    {\fontsize{28}{34}\selectfont\bfseries\textcolor{profublue}{""" + e_agente + r"""}\par}
    \vspace{0.8cm}
    {\color{profugold}\rule{0.4\textwidth}{2pt}\par}
    \vspace{2cm}
    {\large\bfseries Equipo de Inteligencia Artificial\par}
    \vspace{0.5cm}
    {\normalsize Reporte: """ + e_name + r""" \par}
    \vspace{1cm}
    {\normalsize Fecha: """ + today + r""" \par}
    \vfill
\end{titlepage}

%% ═══════════════ CONFIGURACIÓN DEL AGENTE ═══════════════
\section{Configuración del Agente}

El agente \textbf{""" + e_agente + r"""} fue evaluado utilizando el modelo
\textbf{""" + e_modelo + r"""}. A continuación se detallan los parámetros
de configuración con los que se realizó la prueba.

\subsection{Instrucciones del sistema}

Las instrucciones proporcionadas al agente fueron las siguientes:

\vspace{0.4em}
""" + e_instruc + r"""

\subsection{Base de conocimiento}

El agente tuvo acceso a los siguientes documentos o recursos como base de
conocimiento:

\vspace{0.3em}
\quad \textbf{""" + e_kbase + r"""}

\subsection{Parámetros adicionales}

\renewcommand{\arraystretch}{1.35}
\begin{center}
\begin{tabularx}{0.85\textwidth}{l X}
\toprule
\textcolor{profublue}{\textbf{Parámetro}} &
\textcolor{profublue}{\textbf{Valor}} \\
\midrule
Búsqueda web       & """ + busq_web.capitalize() + r""" \\
Conocimiento general & """ + conoc_gen.capitalize() + r""" \\
Orquestación        & """ + (e_orq if e_orq else "---") + r""" \\
Herramientas        & """ + (e_herr if e_herr else "---") + r""" \\
\bottomrule
\end{tabularx}
\end{center}

%% ═══════════════ CONVERSACIÓN DE PRUEBA ═══════════════
\newpage
\section{Conversación de prueba}

A continuación se presentan las preguntas realizadas por el evaluador y las
respuestas generadas por el agente durante la sesión de prueba.

""" + conv_tex + r"""

\vspace{2em}
{\color{profugold}\rule{\textwidth}{1.5pt}}

\begin{center}
\textit{Fin del reporte de evaluación.}
\end{center}

\end{document}
"""
    return latex


# ──────────────────────────────────────────────────────────────────────
# 4. COMPILACIÓN LaTeX → PDF  (ytotech API)
# ──────────────────────────────────────────────────────────────────────

YTOTECH_URL = "https://latex.ytotech.com/builds/sync"


def _sanitize_filename(name: str) -> str:
    """Normaliza un string para usarlo como parte de un nombre de archivo."""
    nfkd = unicodedata.normalize("NFKD", name)
    ascii_only = nfkd.encode("ascii", "ignore").decode("ascii")
    safe = re.sub(r"[^\w\s-]", "", ascii_only).strip()
    return re.sub(r"[\s]+", "_", safe)


def compile_to_pdf(latex_source: str) -> bytes:
    """Envía el LaTeX a ytotech y devuelve el PDF en bytes."""
    payload = {
        "compiler": "pdflatex",
        "resources": [
            {
                "main": True,
                "content": latex_source,
            }
        ],
    }
    resp = requests.post(
        YTOTECH_URL,
        headers={"Content-Type": "application/json"},
        json=payload,
        timeout=120,
    )
    if resp.status_code not in (200, 201):
        raise RuntimeError(
            f"Error al compilar LaTeX (HTTP {resp.status_code}): {resp.text[:500]}"
        )
    return resp.content


# ──────────────────────────────────────────────────────────────────────
# 5. MAIN
# ──────────────────────────────────────────────────────────────────────

def main():
    if len(sys.argv) >= 2:
        project_dir = sys.argv[1]
    else:
        project_dir = "."

    data = parse_txt(project_dir)
    tex = build_latex(data)

    # Crear carpeta output
    output_dir = os.path.join(project_dir, "output")
    os.makedirs(output_dir, exist_ok=True)

    bot_name = _sanitize_filename(data["agente"])
    eval_name = _sanitize_filename(data["evaluador"])
    base_name = f"{bot_name}_{eval_name}_evaluaciones"

    # Guardar .tex en la carpeta output
    tex_path = os.path.join(output_dir, f"{base_name}.tex")
    with open(tex_path, "w", encoding="utf-8") as f:
        f.write(tex)
    print(f"[OK] Archivo .tex generado: {tex_path}")

    # Compilar a PDF
    print("  Compilando PDF via ytotech ...")
    pdf_bytes = compile_to_pdf(tex)

    pdf_path = os.path.join(output_dir, f"{base_name}.pdf")
    with open(pdf_path, "wb") as f:
        f.write(pdf_bytes)

    print(f"[OK] PDF generado: {pdf_path}")
    print(f"  Evaluador : {data['evaluador']}")
    print(f"  Agente    : {data['agente']}")
    print(f"  Modelo    : {data['modelo']}")
    print(f"  Turnos    : {len(data['conversacion'])}")


if __name__ == "__main__":
    main()
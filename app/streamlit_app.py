"""Demo pública: muestra resultados YA calculados en data/processed/.

No llama a la API de Claude, así las visitas no gastan créditos. Para
procesar una RCA nueva se usa la línea de comandos en local (ver README).
"""

import sys
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from rca_extractor.excel import generar_excel  # noqa: E402
from rca_extractor.extractor import cargar  # noqa: E402

PROCESSED = RAIZ / "data" / "processed"
VALIDACION = RAIZ / "validacion"

st.set_page_config(page_title="Compromisos RCA", page_icon="📋", layout="wide")


@st.cache_data
def resultados() -> dict:
    return {p.stem: p for p in sorted(PROCESSED.glob("*.json"))}


@st.cache_data
def tabla(path: str) -> tuple[pd.DataFrame, dict]:
    r = cargar(Path(path))
    df = pd.DataFrame([c.model_dump(mode="json") for c in r.compromisos])
    for col in ("tipo", "componente", "fase"):
        df[col] = df[col].str.replace("_", " ").str.capitalize()
    df["pag"] = df.apply(
        lambda x: str(x.pagina_inicio) if x.pagina_inicio == x.pagina_fin else f"{x.pagina_inicio}-{x.pagina_fin}", axis=1
    )
    return df, r.metadatos.model_dump(mode="json")


@st.cache_data
def excel_bytes(path: str) -> bytes:
    with tempfile.TemporaryDirectory() as d:
        destino = generar_excel(cargar(Path(path)), Path(d) / "matriz.xlsx")
        return destino.read_bytes()


st.title("📋 Extractor de compromisos ambientales de RCA")
st.caption(
    "Lee una Resolución de Calificación Ambiental (SEIA, Chile) y arma la matriz de cumplimiento: "
    "qué hacer, cada cuánto, quién y cómo se acredita, con la página y la cita textual de respaldo. "
    "Proyecto personal de portafolio · resultados precalculados con Claude (la demo no consume API)."
)

disponibles = resultados()
if not disponibles:
    st.warning("Aún no hay resultados en data/processed/. Corre `python -m rca_extractor extraer --todas`.")
    st.stop()

with st.sidebar:
    def _etiqueta(k):
        m = tabla(str(disponibles[k]))[1]
        via = "sesión Claude Code" if m.get("metodo") == "sesion_claude_code" else "API"
        return f"{m.get('proyecto') or k} ({via})"

    elegido = st.selectbox("RCA", list(disponibles), format_func=_etiqueta)
    df, meta = tabla(str(disponibles[elegido]))
    st.markdown("**Filtros**")
    comp = st.multiselect("Componente", sorted(df["componente"].unique()))
    fase = st.multiselect("Fase", sorted(df["fase"].unique()))
    tipo = st.multiselect("Tipo", sorted(df["tipo"].unique()))
    solo_no_verif = st.toggle("Solo citas NO verificadas", help="Compromisos cuya cita no se encontró en la página: revisar a mano.")
    buscar = st.text_input("Buscar texto")
    if meta.get("fuente_url"):
        st.markdown(f"[Ver RCA original]({meta['fuente_url']})")

f = df.copy()
if comp:
    f = f[f["componente"].isin(comp)]
if fase:
    f = f[f["fase"].isin(fase)]
if tipo:
    f = f[f["tipo"].isin(tipo)]
if solo_no_verif:
    f = f[~f["cita_verificada"]]
if buscar:
    texto = f[["titulo", "descripcion", "cita_textual"]].astype(str).agg(" ".join, axis=1)
    f = f[texto.str.contains(buscar, case=False, regex=False)]

st.subheader(meta.get("proyecto") or meta["archivo"])
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Compromisos", len(df))
c2.metric("Citas verificadas", f"{100 * df['cita_verificada'].mean():.0f} %")
c3.metric("Con frecuencia definida", f"{100 * df['frecuencia'].notna().mean():.0f} %")
c4.metric("Páginas de la RCA", meta["paginas"])
if meta.get("metodo") == "sesion_claude_code":
    c5.metric("Extracción", "Sesión Claude Code", help="Compromisos extraídos por Claude dentro de una sesión de Claude Code, "
              "sin llamar a la API; pasan por la misma verificación de citas y deduplicación que el pipeline.")
else:
    c5.metric("Costo de extracción", f"US$ {meta['costo_usd_estimado']:.2f}")

tab_m, tab_g, tab_v, tab_c = st.tabs(["Matriz", "Distribución", "Validación", "Cómo funciona"])

with tab_m:
    st.caption(f"{len(f)} de {len(df)} compromisos")
    st.dataframe(
        f[["id", "titulo", "componente", "fase", "frecuencia", "responsable", "medio_verificacion", "pag", "cita_verificada"]],
        hide_index=True,
        width="stretch",
        column_config={
            "id": "ID", "titulo": st.column_config.TextColumn("Compromiso", width="large"),
            "componente": "Componente", "fase": "Fase", "frecuencia": "Frecuencia", "responsable": "Responsable",
            "medio_verificacion": st.column_config.TextColumn("Medio de verificación", width="medium"),
            "pag": "Pág.", "cita_verificada": st.column_config.CheckboxColumn("Cita ✓"),
        },
    )
    if len(f):
        sel = st.selectbox("Detalle de", f["id"], format_func=lambda i: f"{i} · {f.set_index('id').loc[i, 'titulo']}")
        d = f.set_index("id").loc[sel].map(lambda v: None if pd.isna(v) or v == "" else v)
        st.markdown(f"**{d.titulo}** — {d.descripcion}")
        cols = st.columns(3)
        cols[0].markdown(f"**Tipo:** {d.tipo}  \n**Fase:** {d.fase}  \n**Sección:** {d.seccion_rca or '—'}")
        cols[1].markdown(f"**Frecuencia:** {d.frecuencia or '—'}  \n**Plazo:** {d.plazo or '—'}  \n**Responsable:** {d.responsable or '—'}")
        cols[2].markdown(f"**Verificación:** {d.medio_verificacion or '—'}  \n**Normativa:** {d.normativa_asociada or '—'}")
        icono = "✅" if d.cita_verificada else "⚠️"
        st.info(f"{icono} Pág. {d.pag} · similitud {d.similitud_cita:.0f}/100\n\n> {d.cita_textual}")
    st.download_button(
        "⬇️ Descargar matriz de cumplimiento (Excel)",
        data=excel_bytes(str(disponibles[elegido])),
        file_name=f"matriz_{elegido}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

with tab_g:
    a, b = st.columns(2)
    a.markdown("**Por componente**")
    a.bar_chart(df["componente"].value_counts(), horizontal=True)
    b.markdown("**Por fase**")
    b.bar_chart(df["fase"].value_counts(), horizontal=True)
    st.markdown("**Por tipo de compromiso**")
    st.bar_chart(df["tipo"].value_counts(), horizontal=True)

with tab_v:
    rep = VALIDACION / f"resultado_{elegido}.md"
    if rep.exists():
        st.markdown(rep.read_text(encoding="utf-8"))
    else:
        st.info(
            "Esta RCA no tiene validación manual. La validación contra una extracción hecha a mano "
            "está en la RCA marcada como caso de validación en el README."
        )
    st.caption(
        "Además, cada cita textual se busca automáticamente en la página citada: "
        "si no aparece, el compromiso queda marcado para revisión."
    )

with tab_c:
    st.markdown(
        """
1. **Texto por página.** El PDF se lee localmente y cada página se marca `=== PÁGINA N ===`.
2. **Extracción.** Claude (`claude-opus-5-5`) recibe bloques de páginas y devuelve JSON validado contra un
   esquema: título, descripción, tipo, componente, fase, frecuencia, plazo, responsable, medio de verificación,
   indicador, normativa, sección, páginas y una cita literal.
3. **Verificación de citas.** Cada cita se busca en el texto real de la página (±1). Si no aparece,
   el compromiso se marca para revisión humana: el modelo no puede "inventar" respaldo sin que se note.
4. **Deduplicación.** Se eliminan repeticiones del solape entre bloques y de tablas resumen.
5. **Matriz Excel.** Con columnas de seguimiento (estado, fecha, evidencia) y un resumen con fórmulas.

Aviso: herramienta de apoyo. No reemplaza la lectura de la RCA ni es asesoría de cumplimiento.
"""
    )
    st.json(meta, expanded=False)

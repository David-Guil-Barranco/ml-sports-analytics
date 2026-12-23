"""Barras deslizables de Excel (controles de formulario, sin macros). openpyxl no sabe escribirlas: se añaden al .xlsx ya guardado."""
from __future__ import annotations

import os
import re
import zipfile
from pathlib import Path

REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
VML = ('<xml xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel">'
       '<o:shapelayout v:ext="edit"><o:idmap v:ext="edit" data="{k}"/></o:shapelayout>'
       '<v:shapetype id="_x0000_t201" coordsize="21600,21600" o:spt="201" path="m,l,21600r21600,l21600,xe"><v:stroke joinstyle="miter"/>'
       '<v:path shadowok="f" o:extrusionok="f" strokeok="f" fillok="f" o:connecttype="rect"/><o:lock v:ext="edit" shapetype="t"/></v:shapetype>{formas}</xml>')
FORMA = ('<v:shape id="_x0000_s{n}" type="#_x0000_t201" style="position:absolute;z-index:{z}" stroked="f" strokecolor="windowText [64]" o:insetmode="auto">'
         '<x:ClientData ObjectType="Scroll"><x:Anchor>{ancla}</x:Anchor><x:PrintObject>False</x:PrintObject>'
         '<x:Val>{valor}</x:Val><x:Min>{minimo}</x:Min><x:Max>{maximo}</x:Max><x:Inc>1</x:Inc><x:Page>{pagina}</x:Page><x:Horiz/><x:Dx>16</x:Dx>'
         '<x:FmlaLink>{celda}</x:FmlaLink></x:ClientData></v:shape>')


def barra(celda: str, ancla: tuple, valor: int, minimo: int, maximo: int, pagina: int = 5) -> dict:
    """celda: la que cambia al mover la barra ("$G$2"). ancla: (col, px, fila, px, col, px, fila, px), con columna y fila desde 0."""
    return dict(celda=celda, ancla=", ".join(str(x) for x in ancla), valor=valor, minimo=minimo, maximo=maximo, pagina=pagina)


def anadir(ruta: Path, barras: dict) -> None:
    """barras: {nombre de hoja: [barra(...), ...]}. Reescribe el libro con ellas."""
    barras = {h: b for h, b in barras.items() if b}
    if not barras:
        return
    ruta = Path(ruta)
    with zipfile.ZipFile(ruta) as z:
        archivos = {n: z.read(n) for n in z.namelist()}
    libro, rels = archivos["xl/workbook.xml"].decode(), archivos["xl/_rels/workbook.xml.rels"].decode()
    destino = {re.search(r'\bId="([^"]+)"', t).group(1): re.search(r'Target="([^"]+)"', t).group(1) for t in re.findall(r"<Relationship [^>]+>", rels)}
    hojas = {re.search(r'name="([^"]+)"', t).group(1): destino[re.search(r'r:id="([^"]+)"', t).group(1)].lstrip("/") for t in re.findall(r"<sheet [^>]+>", libro)}
    for k, (hoja, lista) in enumerate(barras.items(), 1):
        ruta_h = hojas[hoja] if hojas[hoja].startswith("xl/") else "xl/" + hojas[hoja]
        x = archivos[ruta_h].decode("utf-8")
        if "<legacyDrawing" in x:
            raise ValueError(f"{hoja}: ya tiene comentarios o controles")
        etiqueta = f'<legacyDrawing xmlns:r="{REL}" r:id="rIdBarras"/>'
        sitio = re.search(r"<(legacyDrawingHF|picture|oleObjects|controls|webPublishItems|tableParts|extLst)\b|</worksheet>", x).start()
        archivos[ruta_h] = (x[:sitio] + etiqueta + x[sitio:]).encode("utf-8")
        ruta_r = ruta_h.replace("worksheets/", "worksheets/_rels/") + ".rels"
        r = archivos.get(ruta_r, b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"></Relationships>').decode("utf-8")
        nuevo = f'<Relationship Id="rIdBarras" Type="{REL}/vmlDrawing" Target="/xl/drawings/barras{k}.vml"/>'
        archivos[ruta_r] = r.replace("</Relationships>", nuevo + "</Relationships>").encode("utf-8")
        formas = "".join(FORMA.format(n=1024 * k + i, z=i, **b) for i, b in enumerate(lista, 1))
        archivos[f"xl/drawings/barras{k}.vml"] = VML.format(k=k, formas=formas).encode("utf-8")
    tipos = archivos["[Content_Types].xml"].decode()
    if 'Extension="vml"' not in tipos:
        tipos = re.sub(r"(<Types [^>]*>)", r'\1<Default Extension="vml" ContentType="application/vnd.openxmlformats-officedocument.vmlDrawing"/>', tipos, count=1)
        archivos["[Content_Types].xml"] = tipos.encode()
    tmp = ruta.with_suffix(".barras.xlsx")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for n, d in archivos.items():
            z.writestr(n, d)
    os.replace(tmp, ruta)

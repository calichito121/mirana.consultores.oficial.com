"""Regenera la tabla de contenidos del informe con números de página calculados desde un PDF (LibreOffice).
Uso: python -m docs.actualizar_toc <docx> """
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from docx import Document
from docx.oxml import parse_xml
from docx.oxml.ns import qn

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
FUENTE = '<w:rFonts w:ascii="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman" w:hAnsi="Times New Roman"/>'


def pdf_paginas(docx):
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", tmp, str(docx)], check=True, capture_output=True, timeout=240)
        pdf = Path(tmp) / (Path(docx).stem + ".pdf")
        texto = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], check=True, capture_output=True, text=True).stdout
        return [re.sub(r"\s+", " ", p) for p in texto.split("\f")]


def encabezados(doc):
    out = []
    for p in doc.paragraphs:
        if p.style.name in ("Heading 1", "Heading 2"):
            marca = p._p.find(qn("w:bookmarkStart"))
            out.append((1 if p.style.name == "Heading 1" else 2, p.text.strip(), marca.get(qn("w:name")) if marca is not None else None))
    return out


def construir(doc, paginas_por_enc):
    sdt = doc.element.body.find(qn("w:sdt"))
    contenido = sdt.find(qn("w:sdtContent"))
    for hijo in list(contenido):
        contenido.remove(hijo)
    n = len(paginas_por_enc)
    for i, (nivel, texto, marca, pagina) in enumerate(paginas_por_enc):
        sangria = '<w:ind w:left="360" w:firstLine="0"/>' if nivel == 2 else ""
        negrita = '<w:b w:val="1"/><w:bCs w:val="1"/>' if nivel == 1 else ""
        rpr = f'<w:rPr>{FUENTE}{negrita}<w:color w:val="000000"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>'
        inicio = (f'<w:r>{rpr}<w:fldChar w:fldCharType="begin"/></w:r><w:r>{rpr}<w:instrText xml:space="preserve"> TOC \\h \\u \\z \\t "Heading 1,1,Heading 2,2," </w:instrText></w:r>'
                  f'<w:r>{rpr}<w:fldChar w:fldCharType="separate"/></w:r>') if i == 0 else ""
        fin = f'<w:r>{rpr}<w:fldChar w:fldCharType="end"/></w:r>' if i == n - 1 else ""
        from xml.sax.saxutils import escape
        enlace = (f'<w:hyperlink w:anchor="{marca}" w:history="1"><w:r>{rpr}<w:t xml:space="preserve">{escape(texto)}</w:t></w:r><w:r>{rpr}<w:tab/></w:r>'
                  f'<w:r>{rpr}<w:t>{pagina}</w:t></w:r></w:hyperlink>') if marca else f'<w:r>{rpr}<w:t xml:space="preserve">{escape(texto)}</w:t></w:r><w:r>{rpr}<w:tab/></w:r><w:r>{rpr}<w:t>{pagina}</w:t></w:r>'
        contenido.append(parse_xml(f'<w:p {W}><w:pPr><w:widowControl w:val="0"/><w:tabs><w:tab w:val="right" w:leader="dot" w:pos="9400"/></w:tabs>'
                                   f'<w:spacing w:before="60" w:lineRule="auto"/>{sangria}</w:pPr>{inicio}{enlace}{fin}</w:p>'))


def quitar_ids_duplicados(doc):
    """Las filas copiadas repiten w14:paraId; se eliminan los duplicados para que Word no pida reparar el archivo."""
    vistos, quitados = set(), 0
    for el in doc.element.body.iter():
        for atributo in list(el.attrib):
            if atributo.endswith("}paraId") or atributo.endswith("}textId"):
                clave = (atributo, el.get(atributo))
                if clave in vistos:
                    del el.attrib[atributo]; quitados += 1
                else:
                    vistos.add(clave)
    return quitados


def main(ruta):
    doc = Document(ruta)
    print("paraId duplicados eliminados:", quitar_ids_duplicados(doc))
    encs = encabezados(doc)
    for pasada in (1, 2):
        paginas = pdf_paginas(ruta)
        inicio = next(i for i, t in enumerate(paginas) if "Mirana Consultores S.A.C. es una Sociedad" in t)
        actual, resultado = inicio, []
        for nivel, texto, marca in encs:
            clave = re.sub(r"\s+", " ", texto)
            for i in range(actual, len(paginas)):
                if clave in paginas[i]:
                    actual = i
                    break
            else:
                print("No se halló:", texto)
            resultado.append((nivel, texto, marca, actual + 1))
        construir(doc, resultado)
        doc.save(ruta)
        doc = Document(ruta)
        print(f"Pasada {pasada}: {len(paginas)} páginas, {len(resultado)} entradas")


if __name__ == "__main__":
    main(sys.argv[1])

"""Utilidades para completar el informe Word respetando el formato del documento original (Times New Roman 12, justificado)."""
import copy
import re
from xml.sax.saxutils import escape

from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm

W = nsdecls("w")
FUENTE = '<w:rFonts w:ascii="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman" w:hAnsi="Times New Roman"/>'


def _runs(texto, size=24, bold=False, italic=False):
    """Convierte 'texto **negrita** normal' en runs con la fuente del documento."""
    out = []
    for i, trozo in enumerate(re.split(r"\*\*", texto)):
        if trozo == "":
            continue
        b = bold or (i % 2 == 1)
        rpr = FUENTE + ("<w:b w:val=\"1\"/><w:bCs w:val=\"1\"/>" if b else "") + ("<w:i w:val=\"1\"/><w:iCs w:val=\"1\"/>" if italic else "")
        rpr += f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
        out.append(f'<w:r><w:rPr>{rpr}</w:rPr><w:t xml:space="preserve">{escape(trozo)}</w:t></w:r>')
    return "".join(out)


def reescribir(par, texto, size=24, bold=False, italic=False):
    """Reemplaza el contenido de un párrafo existente conservando su formato de párrafo (pPr) y marcadores."""
    for hijo in list(par._p):
        if hijo.tag == qn("w:r"):
            par._p.remove(hijo)
    for r in parse_xml(f"<w:p {W}>{_runs(texto, size, bold, italic)}</w:p>"):
        par._p.append(r)


def reescribir_celda(celda, texto, size=19, bold=False):
    reescribir(celda.paragraphs[0], texto, size, bold)
    for extra in celda.paragraphs[1:]:
        extra._p.getparent().remove(extra._p)


class Constructor:
    """Agrega bloques al final del documento (antes de sectPr) con los formatos del original."""

    def __init__(self, doc):
        self.doc = doc
        self.body = doc.element.body
        self.sect = self.body.find(qn("w:sectPr"))
        self._bm = 5000
        self.encabezados = []  # (nivel, texto, bookmark)

    def _add(self, xml):
        el = parse_xml(xml)
        self.sect.addprevious(el)
        return el

    def h1(self, texto, salto=True):
        self._bm += 1
        nombre = f"_heading=h.nuevo{self._bm}"
        salto_xml = '<w:pageBreakBefore w:val="1"/>' if salto else ""
        self._add(f'<w:p {W}><w:pPr><w:pStyle w:val="Heading1"/>{salto_xml}<w:spacing w:after="160" w:before="240" w:lineRule="auto"/></w:pPr>'
                  f'<w:bookmarkStart w:id="{self._bm}" w:name="{nombre}"/><w:bookmarkEnd w:id="{self._bm}"/>{_runs(texto, 24, True)}</w:p>')
        self.encabezados.append((1, texto, nombre))

    def h2(self, texto):
        self._bm += 1
        nombre = f"_heading=h.nuevo{self._bm}"
        self._add(f'<w:p {W}><w:pPr><w:pStyle w:val="Heading2"/><w:spacing w:before="200" w:lineRule="auto"/></w:pPr>'
                  f'<w:bookmarkStart w:id="{self._bm}" w:name="{nombre}"/><w:bookmarkEnd w:id="{self._bm}"/>{_runs(texto, 24, True)}</w:p>')
        self.encabezados.append((2, texto, nombre))

    def sub(self, texto):
        self._add(f'<w:p {W}><w:pPr><w:keepNext w:val="1"/><w:spacing w:after="80" w:before="160" w:lineRule="auto"/></w:pPr>{_runs(texto, 24, True, True)}</w:p>')

    def p(self, texto):
        self._add(f'<w:p {W}><w:pPr><w:spacing w:after="120" w:line="360" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr>{_runs(texto)}</w:p>')

    def bullet(self, texto):
        self._add(f'<w:p {W}><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr><w:spacing w:after="60" w:line="360" w:lineRule="auto"/>'
                  f'<w:ind w:left="720" w:hanging="360"/><w:jc w:val="both"/></w:pPr>{_runs(texto)}</w:p>')

    def nota(self, texto):
        """Párrafo breve en cursiva (aclaraciones, fuentes de tabla)."""
        self._add(f'<w:p {W}><w:pPr><w:spacing w:after="160" w:lineRule="auto"/><w:jc w:val="left"/></w:pPr>{_runs(texto, 20, False, True)}</w:p>')

    def caption_tabla(self, texto):
        self._add(f'<w:p {W}><w:pPr><w:keepNext w:val="1"/><w:spacing w:after="80" w:before="160" w:lineRule="auto"/></w:pPr>{_runs(texto, 24, True)}</w:p>')

    def tabla(self, encabezado, filas, anchos, tam=19, negrita_primera=False):
        total = sum(anchos)
        grid = "".join(f'<w:gridCol w:w="{a}"/>' for a in anchos)

        def celda(txt, ancho, es_enc=False, b=False):
            sombra = '<w:shd w:fill="d9e2f3" w:val="clear"/>' if es_enc else ""
            return (f'<w:tc><w:tcPr><w:tcW w:w="{ancho}" w:type="dxa"/>{sombra}</w:tcPr><w:p><w:pPr><w:spacing w:after="40" w:before="40" w:lineRule="auto"/></w:pPr>'
                    f'{_runs(str(txt), tam, es_enc or b)}</w:p></w:tc>')

        trs = ('<w:tr><w:trPr><w:cantSplit w:val="1"/><w:tblHeader w:val="1"/></w:trPr>' +
               "".join(celda(h, a, True) for h, a in zip(encabezado, anchos)) + "</w:tr>")
        for fila in filas:
            trs += ('<w:tr><w:trPr><w:cantSplit w:val="1"/></w:trPr>' +
                    "".join(celda(c, a, False, negrita_primera and i == 0) for i, (c, a) in enumerate(zip(fila, anchos))) + "</w:tr>")
        borde = lambda lado: f'<w:{lado} w:color="7f7f7f" w:space="0" w:sz="4" w:val="single"/>'  # noqa: E731
        self._add(f'<w:tbl {W}><w:tblPr><w:tblStyle w:val="Table4"/><w:tblW w:w="{total}" w:type="dxa"/><w:jc w:val="left"/><w:tblBorders>'
                  + "".join(borde(l) for l in ("top", "left", "bottom", "right", "insideH", "insideV")) +
                  f'</w:tblBorders><w:tblLayout w:type="fixed"/><w:tblLook w:val="0400"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid>{trs}</w:tbl>')
        self._add(f'<w:p {W}><w:pPr><w:spacing w:after="120" w:lineRule="auto"/></w:pPr></w:p>')  # espacio tras la tabla

    def figura(self, ruta, caption, ancho_cm=16.0, alto_max_cm=17.5):
        from PIL import Image

        w, h = Image.open(ruta).size
        ancho = min(ancho_cm, alto_max_cm * w / h)
        par = self.doc.add_paragraph()
        par.alignment = 1
        par.paragraph_format.keep_with_next = True
        par.paragraph_format.space_before = Cm(0.2)
        par.add_run().add_picture(str(ruta), width=Cm(ancho))
        self._add(f'<w:p {W}><w:pPr><w:spacing w:after="200" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr>{_runs(caption, 20, False, True)}</w:p>')
        # add_paragraph ya insertó el párrafo antes de sectPr; la leyenda se agregó después

    def salto(self):
        self._add(f'<w:p {W}><w:r><w:br w:type="page"/></w:r></w:p>')

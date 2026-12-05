"""Ilustraciones vectoriales (SVG) propias del proyecto: no dependen de internet ni de bancos de imágenes."""

_CORAZON = "M12 17.5s-4.5-2.7-4.5-6A2.5 2.5 0 0112 9.7a2.5 2.5 0 014.5 1.8c0 3.3-4.5 6-4.5 6z"

_GLIFOS = {
    "embarazo": f'<circle cx="12" cy="12" r="7.4" fill="none" stroke="#fff" stroke-width="1.8"/><path d="{_CORAZON}" fill="#fff" transform="translate(0 -0.6)"/>',
    "parto": ('<ellipse cx="12" cy="11.5" rx="2.4" ry="6" fill="#fff"/><ellipse cx="12" cy="11.5" rx="2.4" ry="6" fill="#fff" transform="rotate(-42 12 17)"/>'
              '<ellipse cx="12" cy="11.5" rx="2.4" ry="6" fill="#fff" transform="rotate(42 12 17)"/><path d="M6 19.5h12" stroke="#fff" stroke-width="1.8" stroke-linecap="round"/>'),
    "estimulacion": '<path d="M9 17.5V7.2l8-2v10.3" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><circle cx="7.2" cy="17.6" r="2.2" fill="#fff"/><circle cx="15.2" cy="15.6" r="2.2" fill="#fff"/>',
    "prevencion": ('<path d="M12 4c3 0 5 1.9 5 4.4S14.2 12.5 12 14c-2.2-1.5-5-3-5-5.6S9 4 12 4z" fill="none" stroke="#fff" stroke-width="1.8" stroke-linejoin="round"/>'
                   '<path d="M10.6 13.4L8 20M13.4 13.4L16 20" stroke="#fff" stroke-width="1.8" stroke-linecap="round"/>'),
    "anticonceptivo": '<path d="M5.5 7.5h13M12 7.5V19" stroke="#fff" stroke-width="2.4" stroke-linecap="round"/><circle cx="5.5" cy="7.5" r="1.4" fill="#fff"/><circle cx="18.5" cy="7.5" r="1.4" fill="#fff"/>',
    "salud_sexual": f'<path d="M12 3.2l7 2.8v5.3c0 4.6-3 7.7-7 9.5-4-1.8-7-4.9-7-9.5V6z" fill="none" stroke="#fff" stroke-width="1.8" stroke-linejoin="round"/><path d="{_CORAZON}" fill="#fff"/>',
    "chequeo": '<rect x="5.5" y="4.5" width="13" height="16" rx="2.4" fill="none" stroke="#fff" stroke-width="1.8"/><path d="M9 4.5V3.4h6v1.1M8.8 12.6l2.4 2.4 4-4.6" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
    "robot": ('<rect x="5" y="8" width="14" height="10.5" rx="3.4" fill="none" stroke="#fff" stroke-width="1.8"/><circle cx="9.5" cy="13" r="1.4" fill="#fff"/><circle cx="14.5" cy="13" r="1.4" fill="#fff"/>'
              '<path d="M12 8V5M10.5 5h3M3 12.5v2M21 12.5v2" stroke="#fff" stroke-width="1.8" stroke-linecap="round"/>'),
}
_FONDOS = {"embarazo": ("#F27AA0", "#E8588A"), "parto": ("#B58AE0", "#8E6BC1"), "estimulacion": ("#7FD4B6", "#3FB890"),
           "prevencion": ("#F59CB5", "#E8588A"), "anticonceptivo": ("#8FB8F5", "#5C8EE0"), "salud_sexual": ("#F7A072", "#EC7B4B"),
           "chequeo": ("#7ED66B", "#4FB83A"), "robot": ("#B58AE0", "#E8588A")}


def _una_linea(svg: str) -> str:
    """El HTML debe ir en una sola línea para que Markdown no lo interprete como código."""
    return "".join(l.strip() for l in svg.splitlines())


def icono(nombre: str, tam: int = 56) -> str:
    c1, c2 = _FONDOS.get(nombre, _FONDOS["embarazo"])
    gid = f"gi_{nombre}"
    return (f'<svg width="{tam}" height="{tam}" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
            f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient></defs>'
            f'<rect width="24" height="24" rx="7.5" fill="url(#{gid})"/>{_GLIFOS.get(nombre, _GLIFOS["embarazo"])}</svg>')


def icono_para_servicio(nombre_servicio: str) -> str:
    n = nombre_servicio.lower()
    for clave, glifo in [("embarazo", "embarazo"), ("prenatal", "estimulacion" if "estimul" in n else "embarazo"), ("parto", "parto"),
                         ("cáncer", "prevencion"), ("cancer", "prevencion"), ("anticonceptiv", "anticonceptivo"), ("diu", "anticonceptivo"),
                         ("sexual", "salud_sexual"), ("its", "salud_sexual"), ("chequeo", "chequeo"), ("íntima", "chequeo")]:
        if clave in n:
            return icono(glifo)
    return icono("chequeo")


def hero() -> str:
    return _una_linea('''<svg viewBox="0 0 420 420" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Ilustración de una mujer embarazada sonriendo"><defs>
<linearGradient id="hFondo" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFD3E4"/><stop offset="1" stop-color="#DCCBF6"/></linearGradient>
<linearGradient id="hVestido" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F7799F"/><stop offset="1" stop-color="#E8588A"/></linearGradient></defs>
<path d="M210 22C322 12 402 92 397 207C392 322 300 406 200 401C95 396 20 322 25 212C30 106 105 30 210 22Z" fill="url(#hFondo)"/>
<path d="M58 338C36 286 66 244 108 238C120 290 100 326 58 338Z" fill="#60C644" opacity=".9"/><path d="M82 350C84 312 112 292 144 296C140 330 118 348 82 350Z" fill="#7ED66B" opacity=".9"/>
<path d="M366 330C388 286 360 246 320 240C308 290 326 326 366 330Z" fill="#60C644" opacity=".9"/><path d="M342 352C338 316 312 296 282 300C288 334 308 350 342 352Z" fill="#7ED66B" opacity=".9"/>
<rect x="191" y="170" width="38" height="36" rx="14" fill="#F0BFA4"/>
<path d="M148 218C164 196 256 196 272 218L296 364C252 392 168 392 124 364Z" fill="url(#hVestido)"/>
<ellipse cx="210" cy="302" rx="60" ry="55" fill="#FF9DBA"/><path d="M168 285C185 262 235 262 252 285" fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="3" stroke-linecap="round"/>
<path d="M152 224C124 258 130 302 162 324" fill="none" stroke="#F7799F" stroke-width="24" stroke-linecap="round"/><path d="M268 224C296 258 290 302 258 324" fill="none" stroke="#F7799F" stroke-width="24" stroke-linecap="round"/>
<ellipse cx="170" cy="326" rx="17" ry="12" fill="#F6D2BC"/><ellipse cx="250" cy="326" rx="17" ry="12" fill="#F6D2BC"/>
<circle cx="210" cy="142" r="42" fill="#F6D2BC"/>
<circle cx="236" cy="80" r="21" fill="#5A3A4D"/><path d="M166 142C160 92 198 76 232 86C262 96 266 130 254 152C252 128 238 110 212 110C190 110 174 124 166 142Z" fill="#5A3A4D"/>
<path d="M192 144q6 6 13 0M217 144q6 6 13 0" fill="none" stroke="#5A3A4D" stroke-width="3" stroke-linecap="round"/><path d="M199 160q11 10 22 0" fill="none" stroke="#C44A72" stroke-width="3.2" stroke-linecap="round"/>
<circle cx="187" cy="156" r="7" fill="#FF8FB0" opacity=".55"/><circle cx="233" cy="156" r="7" fill="#FF8FB0" opacity=".55"/>
<path d="M92 118c0-8 12-9 12-1 0-8 12-7 12 1 0 9-12 16-12 16s-12-7-12-16z" fill="#F7799F"/><path d="M330 92c0-7 10-8 10-1 0-7 10-6 10 1 0 8-10 14-10 14s-10-6-10-14z" fill="#B58AE0"/>
<path d="M70 226l4 9 9 4-9 4-4 9-4-9-9-4 9-4z" fill="#fff" opacity=".85"/><path d="M352 176l3 7 7 3-7 3-3 7-3-7-7-3 7-3z" fill="#fff" opacity=".85"/></svg>''')

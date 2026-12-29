import pdfplumber, re, json

pdf_path = "Caderno de Cifras.pdf"
lista = []

def eh_pagina_de_indice(texto):
    linhas = [l.strip() for l in texto.split("\n") if l.strip()]
    if not linhas:
        return True
    linhas_indice = sum(
        1 for l in linhas
        if re.search(r"\.{3,}\s*\d*\s*$", l)
        or re.search(r"^\s*\d{1,3}\s*[-–.]\s*.+\s{3,}\d{1,3}\s*$", l)
    )
    if linhas_indice >= 4 or (linhas_indice / max(1, len(linhas))) > 0.25:
        return True
    cabecalho = " ".join(linhas[:3]).lower()
    if any(p in cabecalho for p in ("índice", "indice", "sumário", "sumario")) and linhas_indice >= 2:
        return True
    return False

padrao_titulo = re.compile(r"^\s*(\d{1,3})\s*(?:[-–.]\s*|\s{2,})([A-ZÀ-Ú].+)$")

with pdfplumber.open(pdf_path) as pdf:
    for num_pag, page in enumerate(pdf.pages, 1):
        texto = page.extract_text(layout=True) or ""
        if eh_pagina_de_indice(texto):
            continue

        # Converte tabulações em 4 espaços fixos e remove \r
        texto = texto.replace("\r\n", "\n").replace("\r", "\n").expandtabs(4)
        linhas = texto.split("\n")

        indices = []
        for idx, linha in enumerate(linhas):
            if "...." in linha:
                continue
            m = padrao_titulo.match(linha)
            if m and not re.search(r"\b(BPM|Tom:|Intro:|Refrão|Estrofe|Verso|Ponte)\b", m.group(2), re.I):
                if len(m.group(2).strip()) <= 75:
                    indices.append(idx)

        blocos = [(0, len(linhas))] if not indices else [
            (ini, indices[k + 1] if k + 1 < len(indices) else len(linhas))
            for k, ini in enumerate(indices)
        ]

        for ini, fim in blocos:
            trecho = linhas[ini:fim]
            while trecho and not trecho[0].strip():
                trecho.pop(0)
            if not trecho:
                continue

            titulo = trecho[0].strip()
            if "nós somos livres" in titulo.lower():
                continue

            conteudo = "\n".join(trecho[1:]).lstrip("\n")
            linhas_uteis = [l for l in conteudo.split("\n") if l.strip()]
            if len(linhas_uteis) < 4 or len(conteudo.strip()) < 80:
                continue

            num_match = re.match(r"^(\d{1,3})", titulo)
            tom_match = re.search(r"\bTom:\s*([A-G][#b]?m?)", conteudo, re.I)

            lista.append({
                "id": "cad-" + (num_match.group(1) if num_match else f"p{num_pag}-{ini}"),
                "title": titulo,
                "type": "musica",
                "key": tom_match.group(1) if tom_match else "",
                "bpm": "",
                "dur": 5,
                "categoria": "louvor",
                "subcategoria": "",
                "escrituraRef": "",
                "escrituraTexto": "",
                "content": conteudo
            })

with open("cifras.js", "w", encoding="utf-8") as f:
    f.write("window.BIBLIOTECA_CIFRAS = " + json.dumps(lista, ensure_ascii=False, indent=2) + ";")

print(f"Pronto! {len(lista)} músicas salvas em cifras.js.")
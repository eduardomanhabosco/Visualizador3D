"""
obj_parser.py
-------------
Parser de arquivos Wavefront .OBJ e .MTL.

Formatos de face suportados:
    f v
    f v//vn
    f v/vt/vn
    f v/vt
Suporta índices negativos (referência relativa ao final da lista).
Ignora comentários (#) e tolera diretivas desconhecidas.
"""

import os


def _parse_index(token, total):
    """
    Converte um índice OBJ (1-based, podendo ser negativo) para 0-based.
    Retorna None se o token estiver vazio.
    """
    if token == "" or token is None:
        return None
    idx = int(token)
    if idx < 0:
        return total + idx  # relativo ao final
    return idx - 1  # 1-based -> 0-based


def parse_mtl(path):
    """
    Carrega um arquivo .mtl e retorna um dict { nome_material: { ... } }.
    Cada material contém pelo menos Kd (cor difusa), e opcionalmente Ka, Ks, Ns, d.
    """
    materials = {}
    if not os.path.isfile(path):
        return materials

    current = None
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            cmd = parts[0].lower()

            if cmd == "newmtl":
                current = parts[1] if len(parts) > 1 else "default"
                materials[current] = {
                    "Kd": [0.8, 0.8, 0.8],
                    "Ka": [0.2, 0.2, 0.2],
                    "Ks": [0.0, 0.0, 0.0],
                    "Ns": 10.0,
                    "d": 1.0,
                }
            elif current is None:
                continue
            elif cmd in ("kd", "ka", "ks") and len(parts) >= 4:
                materials[current][cmd.capitalize()] = [float(parts[1]), float(parts[2]), float(parts[3])]
            elif cmd == "ns" and len(parts) >= 2:
                materials[current]["Ns"] = float(parts[1])
            elif cmd == "d" and len(parts) >= 2:
                materials[current]["d"] = float(parts[1])

    return materials


def parse_obj(path):
    """
    Carrega um arquivo .obj e retorna um dict com:
        vertices : list[ [x,y,z] ]
        normals  : list[ [dx,dy,dz] ]
        uvs      : list[ [u,v] ]
        faces    : list[ { 'verts': [(vi,ti,ni), ...], 'group': str, 'material': str|None } ]
        materials: dict de materiais (carregado do mtllib)
        mtl_file : caminho do .mtl (ou None)
    """
    vertices = []
    normals = []
    uvs = []
    faces = []
    materials = {}
    mtl_file = None
    current_group = "default"
    current_material = None

    obj_dir = os.path.dirname(os.path.abspath(path))

    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            cmd = parts[0].lower()

            if cmd == "v" and len(parts) >= 4:
                vertices.append([float(parts[1]), float(parts[2]), float(parts[3])])

            elif cmd == "vn" and len(parts) >= 4:
                normals.append([float(parts[1]), float(parts[2]), float(parts[3])])

            elif cmd == "vt" and len(parts) >= 3:
                uvs.append([float(parts[1]), float(parts[2])])

            elif cmd == "f":
                face_verts = []
                for token in parts[1:]:
                    sub = token.split("/")
                    vi = _parse_index(sub[0], len(vertices))
                    ti = _parse_index(sub[1], len(uvs)) if len(sub) > 1 else None
                    ni = _parse_index(sub[2], len(normals)) if len(sub) > 2 else None
                    face_verts.append((vi, ti, ni))
                if len(face_verts) >= 3:
                    faces.append({
                        "verts": face_verts,
                        "group": current_group,
                        "material": current_material,
                    })

            elif cmd == "g":
                current_group = parts[1] if len(parts) > 1 else "default"

            elif cmd == "o":
                # Apenas registra como grupo se não há um setado
                current_group = parts[1] if len(parts) > 1 else current_group

            elif cmd == "usemtl":
                current_material = parts[1] if len(parts) > 1 else None

            elif cmd == "mtllib":
                # Pode haver múltiplos arquivos; usamos o primeiro encontrado
                if len(parts) > 1 and mtl_file is None:
                    candidate = os.path.join(obj_dir, parts[1])
                    if os.path.isfile(candidate):
                        mtl_file = candidate
                        materials = parse_mtl(candidate)
            # Outros comandos (s, l, ...) são ignorados silenciosamente

    return {
        "vertices": vertices,
        "normals": normals,
        "uvs": uvs,
        "faces": faces,
        "materials": materials,
        "mtl_file": mtl_file,
    }

"""
mesh.py
-------
Estrutura de malha 3D montada a partir do parser OBJ.

Responsabilidades:
  * Triangular faces com 4+ vértices (fan triangulation)
  * Centralizar a malha na origem (translada pelo centroide)
  * Normalizar a escala para caber em [-1, 1]
  * Calcular normais por face via produto vetorial quando o .obj não tem
  * Calcular V, E, F e a característica de Euler (V - E + F)
"""

import numpy as np


class Mesh:
    def __init__(self, obj_data):
        self.vertices = np.array(obj_data["vertices"], dtype=np.float64) if obj_data["vertices"] else np.zeros((0, 3))
        self.obj_normals = np.array(obj_data["normals"], dtype=np.float64) if obj_data["normals"] else np.zeros((0, 3))
        self.uvs = np.array(obj_data["uvs"], dtype=np.float64) if obj_data["uvs"] else np.zeros((0, 2))
        self.materials = obj_data.get("materials", {})

        raw_faces = obj_data["faces"]

        # Antes de triangular, contamos arestas únicas das faces originais
        # (a fórmula de Euler é V - E + F = 2, com F sendo polígonos, não triângulos)
        self.V_original = len(self.vertices)
        self.F_original = len(raw_faces)
        self.E_original = self._count_unique_edges(raw_faces)

        # Triangulação (fan) — cada face vira N-2 triângulos se tiver N vértices
        self.triangles = self._triangulate(raw_faces)

        # Estatísticas pós-triangulação (para depuração)
        self.V = self.V_original
        self.F = len(self.triangles)
        self.E = self._count_unique_edges_from_triangles(self.triangles)

        # Centralização e normalização — guardamos a matriz aplicada para referência
        self._centralize_and_normalize()

        # Normais por triângulo (calculadas se não vieram do arquivo)
        self.face_normals = self._compute_face_normals()

    # ------------------------------------------------------------------ #
    # Triangulação
    # ------------------------------------------------------------------ #
    @staticmethod
    def _triangulate(raw_faces):
        """Aplica fan triangulation: face (v0,v1,v2,v3,...) -> (v0,v1,v2),(v0,v2,v3),..."""
        triangles = []
        for face in raw_faces:
            verts = face["verts"]
            n = len(verts)
            if n < 3:
                continue
            for i in range(1, n - 1):
                triangles.append({
                    "verts": [verts[0], verts[i], verts[i + 1]],
                    "group": face["group"],
                    "material": face["material"],
                })
        return triangles

    # ------------------------------------------------------------------ #
    # Contagem de arestas únicas
    # ------------------------------------------------------------------ #
    @staticmethod
    def _count_unique_edges(faces):
        edges = set()
        for face in faces:
            verts = [v[0] for v in face["verts"]]
            n = len(verts)
            for i in range(n):
                a = verts[i]
                b = verts[(i + 1) % n]
                edges.add((min(a, b), max(a, b)))
        return len(edges)

    @staticmethod
    def _count_unique_edges_from_triangles(triangles):
        edges = set()
        for tri in triangles:
            verts = [v[0] for v in tri["verts"]]
            for i in range(3):
                a = verts[i]
                b = verts[(i + 1) % 3]
                edges.add((min(a, b), max(a, b)))
        return len(edges)

    # ------------------------------------------------------------------ #
    # Centralização e normalização
    # ------------------------------------------------------------------ #
    def _centralize_and_normalize(self):
        if len(self.vertices) == 0:
            return
        # Centroide -> origem
        centroid = self.vertices.mean(axis=0)
        self.vertices = self.vertices - centroid
        # Normaliza pelo maior eixo, mantendo proporções
        max_extent = np.max(np.abs(self.vertices))
        if max_extent > 1e-12:
            self.vertices = self.vertices / max_extent

    # ------------------------------------------------------------------ #
    # Normais por face (produto vetorial)
    # ------------------------------------------------------------------ #
    def _compute_face_normals(self):
        normals = np.zeros((len(self.triangles), 3), dtype=np.float64)
        for i, tri in enumerate(self.triangles):
            i0, i1, i2 = tri["verts"][0][0], tri["verts"][1][0], tri["verts"][2][0]
            v0 = self.vertices[i0]
            v1 = self.vertices[i1]
            v2 = self.vertices[i2]
            n = np.cross(v1 - v0, v2 - v0)
            length = np.linalg.norm(n)
            if length > 1e-12:
                n = n / length
            normals[i] = n
        return normals

    # ------------------------------------------------------------------ #
    # Estatísticas / Euler
    # ------------------------------------------------------------------ #
    def euler_stats(self):
        """
        Retorna (V, E, F, chi) usando os polígonos originais (antes da triangulação),
        que é a forma "correta" de aplicar a fórmula de Euler em uma malha poligonal.
        Para um sólido fechado e simplesmente conexo, chi = V - E + F = 2.
        """
        chi = self.V_original - self.E_original + self.F_original
        return self.V_original, self.E_original, self.F_original, chi

    def material_for(self, triangle_idx):
        """Retorna o dicionário do material associado ao triângulo, ou None."""
        name = self.triangles[triangle_idx].get("material")
        if name and name in self.materials:
            return self.materials[name]
        return None

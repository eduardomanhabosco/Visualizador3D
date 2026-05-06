"""
renderer.py
-----------
Renderizador 3D por software, desenhando com pygame.draw.

Pipeline (clássico):
    Vertex(local)  --[model]-->  World  --[view]-->  Eye/Camera
        --[projection]-->  Clip  --[divisão por w]-->  NDC
        --[viewport]-->  Pixel
Algoritmo de visibilidade: painter's (ordena por profundidade média).
Iluminação: difusa por face (n . L) + ambiente.
"""

import numpy as np
import pygame

import transform as tx


# Cores do tema
COR_FUNDO = (24, 26, 32)
COR_WIRE = (235, 235, 240)
COR_WIRE_OVER_SOLID = (15, 15, 20)
COR_HUD = (200, 200, 210)
COR_HUD_DESTAQUE = (120, 200, 255)


class Renderer:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.aspect = width / height

        # Modos de exibição: 'wireframe', 'solid', 'both'
        self.mode = "solid"
        # Tipo de projeção: 'perspective' ou 'isometric'
        self.projection_type = "isometric"
        self.backface_culling = True

        # Luz direcional fixa em coordenadas de visão (mundo da câmera)
        L = np.array([0.4, 0.6, 1.0], dtype=np.float64)
        self.light_dir = L / np.linalg.norm(L)

        # Parâmetros de câmera
        self.cam_distance = 3.5  # afasta o modelo da câmera (translação em -Z)
        self.fov_y = np.radians(50.0)
        self.near = 0.1
        self.far = 100.0
        self.ortho_size = 1.6  # metade da altura visível em isométrico

    # ------------------------------------------------------------------ #
    # Construção das matrizes
    # ------------------------------------------------------------------ #
    def view_matrix(self):
        return tx.translation(0, 0, -self.cam_distance)

    def projection_matrix(self):
        if self.projection_type == "perspective":
            return tx.perspective(self.fov_y, self.aspect, self.near, self.far)
        # Ortográfica para a vista isométrica
        h = self.ortho_size
        w = h * self.aspect
        return tx.orthographic(-w, w, -h, h, self.near, self.far)

    # ------------------------------------------------------------------ #
    # Loop principal de renderização
    # ------------------------------------------------------------------ #
    def render(self, screen, mesh, model_matrix):
        screen.fill(COR_FUNDO)

        # 1) Para iluminação, queremos pré-rotação do isométrico aplicada
        #    quando estamos em modo isométrico (a "vista" inclui essa rotação).
        view = self.view_matrix()
        if self.projection_type == "isometric":
            view = view @ tx.isometric_view()

        mv = view @ model_matrix
        proj = self.projection_matrix()
        mvp = proj @ mv

        # 2) Transforma todos os vértices em uma tacada só (eficiente com numpy)
        clip = tx.transform_points(mvp, mesh.vertices)  # Nx4
        eye = tx.transform_points(mv, mesh.vertices)   # Nx4 (para profundidade e culling)

        # Coordenadas de tela (pixels) — divisão por w para perspectiva
        w = clip[:, 3].copy()
        # Evita divisão por zero
        w[np.abs(w) < 1e-12] = 1e-12
        ndc_x = clip[:, 0] / w
        ndc_y = clip[:, 1] / w
        screen_x = (ndc_x * 0.5 + 0.5) * self.width
        screen_y = (1.0 - (ndc_y * 0.5 + 0.5)) * self.height
        screen_pts = np.stack([screen_x, screen_y], axis=1)

        # 3) Transforma normais (apenas rotação) para o espaço da câmera
        normals_view = tx.transform_directions(mv, mesh.face_normals)
        # Renormaliza (escala não-uniforme pode bagunçar)
        norms = np.linalg.norm(normals_view, axis=1, keepdims=True)
        norms[norms < 1e-12] = 1.0
        normals_view = normals_view / norms

        # 4) Monta lista de faces a desenhar com profundidade média
        faces_to_draw = []
        for i, tri in enumerate(mesh.triangles):
            i0 = tri["verts"][0][0]
            i1 = tri["verts"][1][0]
            i2 = tri["verts"][2][0]

            n = normals_view[i]

            # Backface culling: a face olha para a câmera quando n.z > 0
            # (câmera olha em -Z; se a normal aponta em +Z, está vindo de frente)
            if self.backface_culling and self.mode != "wireframe":
                if n[2] <= 0.0:
                    continue

            # Profundidade média (em espaço de câmera; mais negativo = mais longe)
            z_avg = (eye[i0, 2] + eye[i1, 2] + eye[i2, 2]) / 3.0

            # Iluminação difusa: máx(0, n . L) + ambiente
            n_dot_l = max(0.0, float(np.dot(n, self.light_dir)))
            ambient = 0.25
            intensity = ambient + (1.0 - ambient) * n_dot_l

            # Cor base do material (Kd)
            mat = mesh.material_for(i)
            if mat is not None:
                kd = mat["Kd"]
            else:
                kd = [0.75, 0.78, 0.82]

            color = (
                int(max(0, min(255, kd[0] * 255 * intensity))),
                int(max(0, min(255, kd[1] * 255 * intensity))),
                int(max(0, min(255, kd[2] * 255 * intensity))),
            )

            pts = [
                (int(screen_pts[i0, 0]), int(screen_pts[i0, 1])),
                (int(screen_pts[i1, 0]), int(screen_pts[i1, 1])),
                (int(screen_pts[i2, 0]), int(screen_pts[i2, 1])),
            ]

            faces_to_draw.append((z_avg, pts, color))

        # 5) Painter's algorithm — desenha de trás para frente
        faces_to_draw.sort(key=lambda f: f[0])  # ascendente: mais negativo (longe) primeiro

        for _, pts, color in faces_to_draw:
            if self.mode in ("solid", "both"):
                pygame.draw.polygon(screen, color, pts)
            if self.mode == "wireframe":
                pygame.draw.polygon(screen, COR_WIRE, pts, 1)
            elif self.mode == "both":
                pygame.draw.polygon(screen, COR_WIRE_OVER_SOLID, pts, 1)

    # ------------------------------------------------------------------ #
    # Toggles
    # ------------------------------------------------------------------ #
    def cycle_mode(self):
        order = ["solid", "wireframe", "both"]
        idx = order.index(self.mode)
        self.mode = order[(idx + 1) % len(order)]

    def toggle_projection(self):
        self.projection_type = "perspective" if self.projection_type == "isometric" else "isometric"

    def toggle_culling(self):
        self.backface_culling = not self.backface_culling

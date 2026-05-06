"""
Teste de renderização real: roda o renderer com pygame em modo offscreen
('dummy' driver) e salva a saída como PNG para verificação visual.
"""
import os
os.environ["SDL_VIDEODRIVER"] = "dummy"

import sys
sys.path.insert(0, os.path.dirname(__file__))

import numpy as np
import pygame

import transform as tx
from obj_parser import parse_obj
from mesh import Mesh
from renderer import Renderer

pygame.init()
W, H = 800, 600
screen = pygame.Surface((W, H))

renderer = Renderer(W, H)

casos = [
    ("modelos/cubo.obj", "saida_cubo_solid.png", "solid", "isometric", (0.0, 0.0, 0.0)),
    ("modelos/cubo.obj", "saida_cubo_wire.png", "wireframe", "perspective", (0.3, 0.5, 0.0)),
    ("modelos/cubo.obj", "saida_cubo_both.png", "both", "isometric", (0.0, 0.4, 0.2)),
    ("modelos/piramide.obj", "saida_piramide.png", "solid", "isometric", (0.2, 0.6, 0.0)),
    ("modelos/octaedro.obj", "saida_octaedro.png", "solid", "perspective", (0.0, 0.5, 0.3)),
    ("modelos/diamante.obj", "saida_diamante.png", "both", "isometric", (0.0, 0.3, 0.0)),
]

for obj_path, out_path, mode, proj, (rx, ry, rz) in casos:
    data = parse_obj(obj_path)
    mesh = Mesh(data)
    renderer.mode = mode
    renderer.projection_type = proj

    # Aplica uma rotação de exemplo
    model = tx.rotation_x(rx) @ tx.rotation_y(ry) @ tx.rotation_z(rz)
    renderer.render(screen, mesh, model)
    pygame.image.save(screen, out_path)
    print(f"Salvou {out_path}  ({mode}, {proj})")

pygame.quit()
print("Renderização concluída.")

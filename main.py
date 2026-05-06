"""
main.py
-------
Visualizador 3D — loop principal, eventos e HUD.

Uso:
    python main.py                      # carrega modelos/cubo.obj
    python main.py modelos/piramide.obj
    python main.py caminho/para/seu.obj
"""

import os
import sys

import numpy as np
import pygame

import transform as tx
from obj_parser import parse_obj
from mesh import Mesh
from renderer import Renderer, COR_HUD, COR_HUD_DESTAQUE


LARGURA, ALTURA = 1100, 720
TITULO = "Visualizador 3D — Computação Gráfica"


# Estado de transformação aplicada pelo usuário
class EstadoTransformacao:
    def __init__(self):
        self.rot_x = 0.0
        self.rot_y = 0.0
        self.rot_z = 0.0
        self.tx_ = 0.0
        self.ty_ = 0.0
        self.tz_ = 0.0
        self.escala = 1.0

    def reset(self):
        self.__init__()

    def model_matrix(self):
        # Ordem: escala, depois rotação (X*Y*Z), depois translação
        return (
            tx.translation(self.tx_, self.ty_, self.tz_)
            @ tx.rotation_x(self.rot_x)
            @ tx.rotation_y(self.rot_y)
            @ tx.rotation_z(self.rot_z)
            @ tx.scale(self.escala)
        )


def desenhar_hud(screen, font, mesh, renderer, estado, modelo_path):
    """Desenha o painel de instruções e estatísticas no canto."""
    V, E, F, chi = mesh.euler_stats()
    euler_ok = (chi == 2)

    linhas_esq = [
        f"Modelo: {os.path.basename(modelo_path)}",
        f"V={V}  E={E}  F={F}   V-E+F={chi}  " + ("(Euler OK ✓)" if euler_ok else "(superfície aberta ou complexa)"),
        f"Triângulos após triangulação: {len(mesh.triangles)}",
        f"Materiais: {len(mesh.materials)}",
    ]
    linhas_dir = [
        f"Modo: {renderer.mode.upper()}    Projeção: {renderer.projection_type}",
        f"Backface culling: {'ON' if renderer.backface_culling else 'OFF'}",
        f"Escala: {estado.escala:.2f}    Rot: ({np.degrees(estado.rot_x):+.0f}°, "
        f"{np.degrees(estado.rot_y):+.0f}°, {np.degrees(estado.rot_z):+.0f}°)",
        f"Translação: ({estado.tx_:+.2f}, {estado.ty_:+.2f}, {estado.tz_:+.2f})",
    ]

    y = 10
    for linha in linhas_esq:
        surf = font.render(linha, True, COR_HUD_DESTAQUE if y == 10 else COR_HUD)
        screen.blit(surf, (12, y))
        y += 18

    y = 10
    for linha in linhas_dir:
        surf = font.render(linha, True, COR_HUD)
        screen.blit(surf, (LARGURA - surf.get_width() - 12, y))
        y += 18

    # Rodapé com controles
    rodape = [
        "[1/2/3] wireframe / sólido / ambos    [P] projeção    [C] culling    [E] Euler",
        "[Mouse arrastar] rotacionar    [R+X/Y/Z] rotacionar eixo    [S+↑↓] escalar    [T+setas] transladar",
        "[ESC] resetar    [Q] sair",
    ]
    y = ALTURA - len(rodape) * 18 - 8
    for linha in rodape:
        surf = font.render(linha, True, COR_HUD)
        screen.blit(surf, (12, y))
        y += 18


def main():
    # --- carregar modelo ---
    modelo_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join("modelos", "cubo.obj")
    if not os.path.isfile(modelo_path):
        print(f"Arquivo não encontrado: {modelo_path}")
        sys.exit(1)

    print(f"Carregando: {modelo_path}")
    obj_data = parse_obj(modelo_path)
    mesh = Mesh(obj_data)
    V, E, F, chi = mesh.euler_stats()
    print(f"  V={V}  E={E}  F={F}   V-E+F = {chi}")
    print(f"  Triângulos: {len(mesh.triangles)}   Materiais: {len(mesh.materials)}")

    # --- pygame ---
    pygame.init()
    pygame.display.set_caption(TITULO)
    screen = pygame.display.set_mode((LARGURA, ALTURA))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas,couriernew,monospace", 14)

    renderer = Renderer(LARGURA, ALTURA)
    estado = EstadoTransformacao()

    # Velocidades (por segundo)
    VEL_ROT = np.radians(90)      # graus/s para rotações com tecla
    VEL_TRANS = 1.2                # unidades/s para translação
    VEL_ESCALA = 1.6               # fator multiplicativo/s para escala

    arrastando = False

    rodando = True
    while rodando:
        dt = clock.tick(60) / 1000.0  # delta time em segundos

        # ---------------- Eventos ----------------
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                rodando = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q:
                    rodando = False
                elif event.key == pygame.K_ESCAPE:
                    estado.reset()
                elif event.key == pygame.K_p:
                    renderer.toggle_projection()
                elif event.key == pygame.K_c:
                    renderer.toggle_culling()
                elif event.key == pygame.K_1:
                    renderer.mode = "wireframe"
                elif event.key == pygame.K_2:
                    renderer.mode = "solid"
                elif event.key == pygame.K_3:
                    renderer.mode = "both"
                elif event.key == pygame.K_e:
                    print(f"Fórmula de Euler: V({V}) - E({E}) + F({F}) = {chi}"
                          + ("   ✓ Sólido fechado" if chi == 2 else "   (não-fechado/genus>0)"))

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                arrastando = True
            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                arrastando = False
            elif event.type == pygame.MOUSEMOTION and arrastando:
                # Rotação contínua via arrastar (BÔNUS)
                dx, dy = event.rel
                estado.rot_y += dx * 0.008
                estado.rot_x += dy * 0.008

        # ---------------- Estado contínuo do teclado ----------------
        keys = pygame.key.get_pressed()

        # Modo escala (segurar S, usar setas Up/Down)
        if keys[pygame.K_s]:
            if keys[pygame.K_UP]:
                estado.escala *= (1.0 + (VEL_ESCALA - 1.0) * dt)
            if keys[pygame.K_DOWN]:
                estado.escala /= (1.0 + (VEL_ESCALA - 1.0) * dt)
            # limite mínimo
            if estado.escala < 0.05:
                estado.escala = 0.05

        # Modo translação (segurar T + setas)
        elif keys[pygame.K_t]:
            if keys[pygame.K_LEFT]:
                estado.tx_ -= VEL_TRANS * dt
            if keys[pygame.K_RIGHT]:
                estado.tx_ += VEL_TRANS * dt
            if keys[pygame.K_UP]:
                estado.ty_ += VEL_TRANS * dt
            if keys[pygame.K_DOWN]:
                estado.ty_ -= VEL_TRANS * dt
            if keys[pygame.K_PAGEUP]:
                estado.tz_ += VEL_TRANS * dt
            if keys[pygame.K_PAGEDOWN]:
                estado.tz_ -= VEL_TRANS * dt

        # Modo rotação (segurar R + X/Y/Z)
        elif keys[pygame.K_r]:
            if keys[pygame.K_x]:
                estado.rot_x += VEL_ROT * dt
            if keys[pygame.K_y]:
                estado.rot_y += VEL_ROT * dt
            if keys[pygame.K_z]:
                estado.rot_z += VEL_ROT * dt

        # ---------------- Renderização ----------------
        model = estado.model_matrix()
        renderer.render(screen, mesh, model)
        desenhar_hud(screen, font, mesh, renderer, estado, modelo_path)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()

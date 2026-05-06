"""
transform.py
------------
Matrizes 4x4 para transformações geométricas em 3D.

Convenção: vetor coluna. Para aplicar M em v: v' = M @ v.
Para compor T depois de R depois de S: M = T @ R @ S (aplicado da direita p/ esquerda).
"""

import numpy as np


def identity():
    """Matriz identidade 4x4."""
    return np.eye(4, dtype=np.float64)


def translation(tx, ty, tz):
    """Matriz de translação."""
    m = np.eye(4, dtype=np.float64)
    m[0, 3] = tx
    m[1, 3] = ty
    m[2, 3] = tz
    return m


def scale(sx, sy=None, sz=None):
    """Matriz de escala (uniforme se só sx for passado)."""
    if sy is None:
        sy = sx
    if sz is None:
        sz = sx
    m = np.eye(4, dtype=np.float64)
    m[0, 0] = sx
    m[1, 1] = sy
    m[2, 2] = sz
    return m


def rotation_x(angle):
    """Rotação em torno do eixo X (em radianos)."""
    c, s = np.cos(angle), np.sin(angle)
    m = np.eye(4, dtype=np.float64)
    m[1, 1] = c
    m[1, 2] = -s
    m[2, 1] = s
    m[2, 2] = c
    return m


def rotation_y(angle):
    """Rotação em torno do eixo Y (em radianos)."""
    c, s = np.cos(angle), np.sin(angle)
    m = np.eye(4, dtype=np.float64)
    m[0, 0] = c
    m[0, 2] = s
    m[2, 0] = -s
    m[2, 2] = c
    return m


def rotation_z(angle):
    """Rotação em torno do eixo Z (em radianos)."""
    c, s = np.cos(angle), np.sin(angle)
    m = np.eye(4, dtype=np.float64)
    m[0, 0] = c
    m[0, 1] = -s
    m[1, 0] = s
    m[1, 1] = c
    return m


def perspective(fov_y_rad, aspect, near, far):
    """
    Matriz de projeção em perspectiva.
    Câmera na origem olhando para -Z (convenção OpenGL).
    """
    f = 1.0 / np.tan(fov_y_rad / 2.0)
    m = np.zeros((4, 4), dtype=np.float64)
    m[0, 0] = f / aspect
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = (2.0 * far * near) / (near - far)
    m[3, 2] = -1.0
    return m


def orthographic(left, right, bottom, top, near, far):
    """Matriz de projeção ortográfica (usada para a vista isométrica)."""
    m = np.eye(4, dtype=np.float64)
    m[0, 0] = 2.0 / (right - left)
    m[1, 1] = 2.0 / (top - bottom)
    m[2, 2] = -2.0 / (far - near)
    m[0, 3] = -(right + left) / (right - left)
    m[1, 3] = -(top + bottom) / (top - bottom)
    m[2, 3] = -(far + near) / (far - near)
    return m


def isometric_view():
    """
    Rotação que produz uma vista isométrica clássica.
    Combina rotação em Y de 45° e em X de ~35.264°.
    """
    return rotation_x(np.radians(35.264)) @ rotation_y(np.radians(45.0))


def transform_points(matrix, points):
    """
    Aplica uma matriz 4x4 em um array Nx3 de pontos.
    Retorna um array Nx4 (coordenadas homogêneas após a transformação).
    """
    n = len(points)
    homog = np.hstack([points, np.ones((n, 1), dtype=np.float64)])
    return (matrix @ homog.T).T  # Nx4


def transform_directions(matrix, dirs):
    """
    Aplica a parte rotacional (3x3 superior esquerda) da matriz em vetores de direção.
    Usado para transformar normais (sem aplicar translação).
    """
    rot = matrix[:3, :3]
    return (rot @ dirs.T).T

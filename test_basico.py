"""Testes rápidos sem display: parser, mesh, transform."""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import numpy as np
import transform as tx
from obj_parser import parse_obj
from mesh import Mesh

print("=" * 70)
print("TESTE 1 — Transform: translação, escala, rotação")
print("=" * 70)
v = np.array([[1, 0, 0]])
T = tx.translation(2, 3, 4)
out = tx.transform_points(T, v)
print(f"  T(2,3,4) * (1,0,0) = {out[0,:3]}  (esperado: [3, 3, 4])")
assert np.allclose(out[0, :3], [3, 3, 4])

R = tx.rotation_z(np.pi / 2)
out = tx.transform_points(R, np.array([[1, 0, 0]]))
print(f"  Rz(90°) * (1,0,0) = {out[0,:3]}  (esperado: [0, 1, 0])")
assert np.allclose(out[0, :3], [0, 1, 0], atol=1e-9)

S = tx.scale(2)
out = tx.transform_points(S, np.array([[1, 1, 1]]))
print(f"  S(2) * (1,1,1) = {out[0,:3]}  (esperado: [2, 2, 2])")
assert np.allclose(out[0, :3], [2, 2, 2])

print("  ✓ OK\n")

print("=" * 70)
print("TESTE 2 — Parser: cubo.obj")
print("=" * 70)
data = parse_obj("modelos/cubo.obj")
print(f"  Vértices: {len(data['vertices'])}  (esperado 8)")
print(f"  Normais: {len(data['normals'])}  (esperado 6)")
print(f"  Faces: {len(data['faces'])}  (esperado 6 quads)")
print(f"  Materiais: {len(data['materials'])}")
print(f"  MTL file: {data['mtl_file']}")
assert len(data['vertices']) == 8
assert len(data['faces']) == 6
assert len(data['materials']) >= 6
print("  ✓ OK\n")

print("=" * 70)
print("TESTE 3 — Mesh: triangulação + Euler do cubo")
print("=" * 70)
mesh = Mesh(data)
V, E, F, chi = mesh.euler_stats()
print(f"  V={V}, E={E}, F={F}, V-E+F = {chi}  (esperado: 8, 12, 6, 2)")
print(f"  Triângulos após fan triangulation: {len(mesh.triangles)}  (esperado: 12)")
print(f"  Shape de vertices normalizados: {mesh.vertices.shape}")
print(f"  Bounding box após normalização: min={mesh.vertices.min(axis=0)}, max={mesh.vertices.max(axis=0)}")
assert V == 8 and E == 12 and F == 6 and chi == 2
assert len(mesh.triangles) == 12
print("  ✓ OK\n")

print("=" * 70)
print("TESTE 4 — Parser: pirâmide.obj (mistura de tri e quad)")
print("=" * 70)
data = parse_obj("modelos/piramide.obj")
mesh = Mesh(data)
V, E, F, chi = mesh.euler_stats()
print(f"  V={V}, E={E}, F={F}, V-E+F = {chi}  (esperado: 5, 8, 5, 2)")
print(f"  Triângulos: {len(mesh.triangles)}  (4 triângulos + 1 quad → 4 + 2 = 6)")
assert V == 5 and chi == 2
assert len(mesh.triangles) == 6
print("  ✓ OK\n")

print("=" * 70)
print("TESTE 5 — Parser: diamante.obj (índices NEGATIVOS)")
print("=" * 70)
data = parse_obj("modelos/diamante.obj")
mesh = Mesh(data)
V, E, F, chi = mesh.euler_stats()
print(f"  V={V}, E={E}, F={F}, V-E+F = {chi}  (esperado: 8, 18, 12, 2)")
# Verifica que índices negativos foram resolvidos corretamente
# Os índices 'apex' (-2 e -1) viram 6 e 7 (0-based)
for tri in mesh.triangles[:3]:
    print(f"    Tri verts: {[v[0] for v in tri['verts']]}  material={tri['material']}")
assert V == 8 and chi == 2
print("  ✓ OK\n")

print("=" * 70)
print("TESTE 6 — Parser: octaedro.obj")
print("=" * 70)
data = parse_obj("modelos/octaedro.obj")
mesh = Mesh(data)
V, E, F, chi = mesh.euler_stats()
print(f"  V={V}, E={E}, F={F}, V-E+F = {chi}  (esperado: 6, 12, 8, 2)")
assert V == 6 and chi == 2
print("  ✓ OK\n")

print("=" * 70)
print("TESTE 7 — Normais por face (cubo): apontam para fora?")
print("=" * 70)
data = parse_obj("modelos/cubo.obj")
mesh = Mesh(data)
# Para cada triângulo, verifica que a normal aponta no mesmo sentido do
# centroide do triângulo (já que o cubo está centralizado na origem)
ok = 0
for i, tri in enumerate(mesh.triangles):
    indices = [v[0] for v in tri["verts"]]
    centroid = mesh.vertices[indices].mean(axis=0)
    n = mesh.face_normals[i]
    if np.dot(n, centroid) > 0:
        ok += 1
print(f"  {ok}/{len(mesh.triangles)} triângulos com normal apontando para fora")
assert ok == len(mesh.triangles)
print("  ✓ OK\n")

print("=" * 70)
print("Todos os testes passaram! 🎉")
print("=" * 70)

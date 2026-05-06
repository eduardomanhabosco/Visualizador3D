# Visualizador 3D — Computação Gráfica

Visualizador interativo de modelos 3D escrito em **Python + pygame + numpy**, sem usar OpenGL: toda a matemática (transformações, projeção, iluminação, culling, painter's algorithm) é implementada manualmente com matrizes 4×4, em **software rendering**. Atende aos requisitos da atividade EI 03 e da Aula 08 (Visualizador 3D de Polígonos).

## Pipeline implementado

```
   .obj/.mtl ──► Parser ──► Mesh ──► (model · view · projection)
                                        │
                                        ▼
                               Backface culling (sinal de Nz)
                                        │
                                        ▼
                            Iluminação por face (n · L + ambiente)
                                        │
                                        ▼
                          Painter's algorithm (sort por Z médio)
                                        │
                                        ▼
                           pygame.draw.polygon  →  tela
```

## Requisitos atendidos

### Etapa 1 — Parser .obj
- [x] Lê vértices `v`, normais `vn` e UVs `vt`
- [x] Suporta os 3 formatos de face: `f v`, `f v//vn`, `f v/vt/vn`
- [x] **Índices negativos** (referência relativa ao final da lista)
- [x] Ignora comentários `#` e grupos `g` sem quebrar
- [x] Carrega MTL via `mtllib` e aplica material por grupo via `usemtl`
- [x] **★ Bônus:** mostra V, E, F e verifica fórmula de Euler (V − E + F = 2) na HUD

### Etapa 2 — Geometria
- [x] Conecta índices das faces para construir lista de triângulos
- [x] **Fan triangulation** automática para polígonos com 4+ vértices
- [x] Calcula centroide e translada para a origem
- [x] Normaliza escala para caber em `[-1, 1]`
- [x] Calcula normais por face via produto vetorial quando o .obj não as fornece

### Etapa 3 — Renderização
- [x] **Projeção isométrica** (padrão) e **perspectiva** (tecla **P** alterna)
- [x] Modo **wireframe**, **sólido** (com Kd do MTL) e **ambos simultaneamente** (★ bônus)
- [x] Backface culling pelo sinal da componente Z da normal da face
- [x] Iluminação difusa por face: `intensidade = ambiente + (1 − ambiente) · max(0, n̂ · L̂)`
- [x] **★ Bônus:** cor diferente por material

### Etapa 4 — Transformações 3D
- [x] **Escala** (S + ↑/↓), **rotação** (R + X/Y/Z), **translação** (T + setas)
- [x] Todas via matrizes 4×4 (model matrix)
- [x] Tecla **ESC** reseta ao estado inicial
- [x] **★ Bônus:** rotação contínua via arrastar do mouse

## Instalação e execução

```bash
pip install -r requirements.txt
python main.py                      # carrega o cubo por padrão
python main.py modelos/piramide.obj
python main.py modelos/octaedro.obj
python main.py modelos/diamante.obj
python main.py caminho/para/seu_modelo.obj
```

Funciona em Windows, Linux e macOS (Python 3.9+).

## Controles

| Tecla / mouse                | Ação                                                       |
|------------------------------|------------------------------------------------------------|
| `1` / `2` / `3`              | Modo wireframe / sólido / ambos                            |
| `P`                          | Alterna projeção (isométrica ↔ perspectiva)                |
| `C`                          | Liga/desliga backface culling                              |
| `E`                          | Imprime no console as estatísticas de Euler                |
| **R + X / Y / Z** (segurar)  | Rotaciona em torno do eixo                                 |
| **S + ↑ / ↓** (segurar)      | Escala uniforme                                            |
| **T + ↑/↓/←/→** (segurar)    | Translação no plano da tela                                |
| **T + PgUp/PgDn**            | Translação em Z                                            |
| **Mouse arrastar (botão E)** | Rotação contínua (orbit)                                   |
| `ESC`                        | Reset                                                      |
| `Q`                          | Sair                                                       |

## Estrutura

```
visualizador3d/
├── main.py             # Loop principal, eventos, HUD
├── obj_parser.py       # Parser OBJ + MTL
├── mesh.py             # Triangulação, normalização, normais, Euler
├── transform.py        # Matrizes 4x4 e projeções
├── renderer.py         # Pipeline de renderização (sw)
├── requirements.txt
├── test_basico.py      # Testes (parser, mesh, transformações)
├── test_render.py      # Geração de PNGs de validação visual
└── modelos/
    ├── materiais.mtl   # Paleta compartilhada
    ├── cubo.obj        # 6 quads, 1 material por face
    ├── piramide.obj    # 4 tris + 1 quad (testa fan triangulation)
    ├── octaedro.obj    # 8 tris, sem normais (calcula via produto vetorial)
    └── diamante.obj    # 12 tris, usa ÍNDICES NEGATIVOS no .obj
```

## Testes

```bash
python test_basico.py    # 7 testes: transform, parser, mesh, normais, Euler
python test_render.py    # gera PNGs em saida_*.png para conferência visual
```

Saída esperada do `test_basico.py`:

```
TESTE 1 — Transform: ...                  ✓ OK
TESTE 2 — Parser: cubo.obj                ✓ OK
TESTE 3 — Mesh: triangulação + Euler      ✓ OK   (V=8, E=12, F=6, χ=2)
TESTE 4 — Parser: piramide.obj            ✓ OK   (V=5, E=8,  F=5, χ=2)
TESTE 5 — Parser: diamante.obj (neg idx)  ✓ OK   (V=8, E=18, F=12, χ=2)
TESTE 6 — Parser: octaedro.obj            ✓ OK   (V=6, E=12, F=8, χ=2)
TESTE 7 — Normais por face apontam fora   ✓ OK   (12/12)
```

## Notas de implementação

- **Por que software rendering?** Não usar PyOpenGL/ModernGL torna explícito todo o pipeline: cada etapa (model → view → projection → divisão por w → viewport → culling → sort → preenchimento) está visível no código, o que facilita defender as decisões na apresentação.
- **Painter's algorithm (sort por Z médio)** funciona bem em sólidos convexos e em modelos que não se interpenetram. Para malhas mais complexas o ideal seria Z-buffer, mas isso fica fora do escopo da atividade.
- **Fórmula de Euler** é calculada com base nas faces *poligonais* originais (antes da triangulação) e nas arestas únicas — é assim que ela vale `χ = 2` para sólidos fechados como cubo, pirâmide, octaedro e diamante.
- **Normalização** garante que qualquer .obj externo entre na tela com tamanho razoável; a câmera está fixa em `(0, 0, +3.5)` olhando para a origem.

## Referências

- CONCI, A.; AZEVEDO, E.; LETA, F. R. *Computação Gráfica: Teoria e Prática*. 2. ed. Elsevier, 2008. (Cap. 2 — Vetores e Matrizes; Cap. 3 — Transformações Geométricas)
- DE VRIES, J. *LearnOpenGL*. Disponível em: https://learnopengl.com (referência conceitual de pipeline)
- SHREINER, D. et al. *OpenGL Programming Guide*. 7ª ed., Cap. 2.

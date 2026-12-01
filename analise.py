from dataclasses import dataclass, field
from grafo import Grafo, Aresta

"""
    Cada função retorna um dict que mapeia variável analisada para os efeitos observados
    As variáveis (A, B, C, etc...) estão sendo adotadas como strings, pois é assim que estão armazenadas no .json 
"""

@dataclass
class Causa:
    tipo: str           # "auto-estimulo", "ciclo +", etc...
    arestas: list[Aresta]
    texto: str

@dataclass
class Classificacao:
    variavel: str
    classe: str         # "ilimitado", "condicional", "extinguivel", etc
    causas: list[Causa] = field(default_factory=list)

@dataclass
class RelatorioNocaute:
    removida: str
    arestas_removidas: list[Aresta]
    modulacoes_perdidas: list[Aresta]   # Arestas que tinham x em pos (a interação inteira some)
    sem_entrada: list[str]              # Variáveis que ficaram sem nenhuma aresta chegando
    sem_producao: list[str]             # Perderam todas as fontes (+ ou -+) de outras variáveis
    descendentes_afetados: list[str]    # Alcançáveis a partir de x
    texto: str

PRODUCAO = ("+", "-+")      # Tipos de aresta que criam população

def _producao_externa(g: Grafo, v: str) -> list[Aresta]:
    return [a for a in g.arestas_chegando(v) if a.tipo in PRODUCAO and not a.laco()]

def _texto_aresta(a: Aresta) -> str:
    texto = a.origem + " " + a.tipo + "-> " + a.destino
    if a.pos:
        texto += " [pos " + ",".join(a.pos) + "]"
    return texto

def _influencia(g: Grafo) -> dict[str, set[str]]:
    adj: dict[str, set[str]] = {v: set() for v in g.vertices}
    for a in g.arestas:
        afetados = {a.destino}
        if a.tipo == "-+":
            afetados.add(a.origem)      # -+ também consome a origem
        for quem in [a.origem] + a.pos + a.neg:
            if quem in adj:
                adj[quem] |= afetados
    return adj


def efeitos_nocaute(g: Grafo) -> dict[str, RelatorioNocaute]:
    adj = _influencia(g)
    resultado = {}

    for x in g.vertices:
        novo = g.nocaute(x)

        removidas = [a for a in g.arestas if a.origem == x or a.destino == x]
        modulacoes = [a for a in g.arestas if a not in removidas and x in a.pos]

        sem_entrada = []
        sem_producao = []
        for v in novo.vertices:
            if g.arestas_chegando(v) and not novo.arestas_chegando(v):
                sem_entrada.append(v)
            if _producao_externa(g, v) and not _producao_externa(novo, v):
                sem_producao.append(v)

        # Tudo que x alcançava (transitivo)
        vistos = set()
        fila = [x]
        while fila:
            u = fila.pop(0)
            for w in adj[u]:
                if w != x and w not in vistos:
                    vistos.add(w)
                    fila.append(w)
        descendentes = [v for v in g.vertices if v in vistos]

        linhas = ["Nocaute de " + x + ":"]
        linhas.append("  arestas removidas: " + (", ".join(_texto_aresta(a) for a in removidas) or "nenhuma"))
        linhas.append("  interações que dependiam de " + x + " (pos) e sumiram: "
                      + (", ".join(_texto_aresta(a) for a in modulacoes) or "nenhuma"))
        linhas.append("  ficaram sem aresta chegando: " + (", ".join(sem_entrada) or "nenhuma"))
        linhas.append("  ficaram sem fonte de produção externa: " + (", ".join(sem_producao) or "nenhuma"))
        linhas.append("  variáveis que dependiam de " + x + ": " + (", ".join(descendentes) or "nenhuma"))

        resultado[x] = RelatorioNocaute(x, removidas, modulacoes, sem_entrada,
                                        sem_producao, descendentes, "\n".join(linhas))
    return resultado

def loops_de_crescimento(g: Grafo) -> dict[str, list[Causa]]:
    pass

def classificar_crescimento(g: Grafo) -> dict[str, Classificacao]:
    pass

def loops_de_eleminacao(g: Grafo) -> dict[str, list[Causa]]:
    pass

def classificar_extinsao(g: Grafo) -> dict[str, Classificacao]:
    pass
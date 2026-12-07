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

def _fontes(a: Aresta) -> list[str]:
    # Quem precisa estar presente para o termo de produção da aresta existir
    # (o termo é multiplicado por A e por cada variável de pos).
    # Em laço (A + -> A) a origem é o próprio destino, então só contam os pos.
    if a.laco():
        return a.pos
    return [a.origem] + a.pos

def _arestas_producao(g: Grafo) -> list[Aresta]:
    # Arestas "+" e "-+" (laço "-+" não existe biologicamente, é ignorado)
    return [a for a in g.arestas if a.tipo in PRODUCAO and not (a.laco() and a.tipo == "-+")]

def _inibicoes(g: Grafo, v: str) -> list[Aresta]:
    return [a for a in g.arestas_chegando(v) if a.tipo == "-" and not a.laco()]


def _drenos(g: Grafo, v: str) -> list[Aresta]:
    # Perdas de v proporcionais a v e incondicionais (sem pos):
    # morte (A - -> A) ou diferenciação saindo de v (A -+ -> B)
    resultado = []
    for a in g.arestas_saindo(v):
        if a.pos:
            continue
        if a.laco() and a.tipo == "-":
            resultado.append(a)
        elif not a.laco() and a.tipo == "-+":
            resultado.append(a)
    return resultado

def _alcance(g: Grafo, origens: list[str], E: set[str] | None = None) -> dict:
    # BFS pelas arestas de produção, partindo de 'origens'.
    # Devolve pai[v] = (aresta, fonte) ou None para as origens.
    # Arestas com alguma fonte em E (extinta) estão mortas e não propagam.
    E = E or set()
    pai: dict = {o: None for o in origens}
    fila = list(origens)
    while fila:
        s = fila.pop(0)
        for a in _arestas_producao(g):
            if a.laco() or s not in _fontes(a):
                continue
            if any(f in E for f in _fontes(a)):
                continue
            if a.destino not in pai:
                pai[a.destino] = (a, s)
                fila.append(a.destino)
    return pai

def _componentes(g: Grafo) -> dict[str, frozenset[str]]:
    # Componentes fortemente conexas do grafo de produção (origem -> destino)
    alcance = {}
    for v in g.vertices:
        alcance[v] = set(_alcance(g, [v]).keys())
    comp = {}
    for v in g.vertices:
        comp[v] = frozenset(u for u in g.vertices if u in alcance[v] and v in alcance[u])
    return comp

def _componente_extinguivel(g: Grafo, C: frozenset[str], E: set[str]) -> bool:
    for a in g.arestas:
        if a.destino not in C or a.tipo not in PRODUCAO:
            continue
        if a.laco():
            # Auto-estímulo vivo (pos todos presentes) = reposição própria
            if a.tipo == "+" and all(p not in E for p in a.pos):
                return False
            continue
        fora = [s for s in _fontes(a) if s not in C]
        viva = all(s not in E for s in fora)
        if not viva:
            continue
        if a.origem not in C:
            return False        # Reposição vinda de fora e que não vai sumir
        if a.tipo == "+":
            return False        # Aresta que não consome dentro da componente: amplifica
    # Precisa de um dreno que de fato retire massa da componente
    for a in g.arestas:
        if a.origem in C and not a.pos:
            if a.laco() and a.tipo == "-":
                return True
            if not a.laco() and a.tipo == "-+" and a.destino not in C:
                return True
    return False

def _extintas(g: Grafo) -> set[str]:
    # E = variáveis cuja extinção é garantida pela topologia (menor ponto fixo)
    comp = _componentes(g)
    E: set[str] = set()
    mudou = True
    while mudou:
        mudou = False
        for C in set(comp.values()):
            if C <= E:
                continue
            if _componente_extinguivel(g, C, E):
                E |= C
                mudou = True
    return E


def _reduziveis(g: Grafo, E: set[str]) -> set[str]:
    R = set(E)
    mudou = True
    while mudou:
        mudou = False
        for v in g.vertices:
            if v in R:
                continue
            if _inibicoes(g, v):
                R.add(v)
                mudou = True
                continue
            if not _drenos(g, v):
                continue
            ok = True
            for a in g.arestas_chegando(v):
                if a.tipo not in PRODUCAO or (a.laco() and a.tipo == "-+"):
                    continue
                if not any(s in R for s in _fontes(a) if s != v):
                    ok = False
                    break
            if ok:
                R.add(v)
                mudou = True
    return R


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
    causas: dict[str, list[Causa]] = {v: [] for v in g.vertices}
    
    for a in g.arestas:
        if a.laco() and a.tipo == '+':
            tempCausa = Causa("auto-estímulo", [a], _texto_aresta(a))
            causas[a.origem].append(tempCausa)

    for ciclo in g.ciclos():
        if len(ciclo) > 1:
            numArestasNegativas = sum(1 for a in ciclo if a.tipo == '-')
            if numArestasNegativas%2 == 0:
                texto = g.caminho_texto(ciclo)
                for a in ciclo:
                    tempCausa = Causa("ciclo", ciclo, texto)
                    causas[a.origem].append(tempCausa)
    flag = True
    while flag:
        flag = False
        for a in g.arestas:
            if not a.laco() and a.tipo in {"+", "-+"} and causas[a.origem] and not causas[a.destino]:
                tempCausa = Causa("propagação", [a], _texto_aresta(a))
                causas[a.destino].append(tempCausa)
                flag = True

    return causas

def classificar_crescimento_infinito(g: Grafo) -> dict[str, Classificacao]:
    classificacao: dict[str, str] = {}

    crescimento = loops_de_crescimento(g)
    celulasExtintas = _extintas(g)
    celulasReduzidas = _reduziveis(g, celulasExtintas)

    for v in g.vertices:
        if v in celulasExtintas:
            classe = "extinguivel"
        elif not crescimento[v]:
            classe = "limitado"
        elif v in celulasReduzidas:
            classe = "condicional"
        else:
            classe = "ilimitado"

        classificacao[v] = Classificacao(
            variavel=v,
            classe=classe,
            causas=crescimento[v],
        )

    return classificacao

def calcular_metrica_influencia(g: Grafo) -> dict[str, int]:
    influencia : dict[str, int] = {}
    for v in g.vertices:
        moduladorSomador = sum(1 for a in g.arestas if v in a.pos or v in a.neg)
        influenciaSomador = sum(1 for a in g.arestas if v == a.origem)
        influencia[v] = moduladorSomador + influenciaSomador
    
    return influencia

def calcular_maior_influencia(influencia : dict[str, int]) -> list[str, int]:
    maiorValor = max(influencia.values())
    maisInfluentes = [(v, valor) for v, valor in influencia.items() if valor == maiorValor]

    return maisInfluentes    

def loops_de_eleminacao(g: Grafo) -> dict[str, list[Causa]]:
    E = _extintas(g)
    R = _reduziveis(g, E)
    comp = _componentes(g)
    causas: dict[str, list[Causa]] = {v: [] for v in g.vertices}

    for v in g.vertices:
        if v in R:
            for a in _drenos(g, v):
                if a.laco():
                    causas[v].append(Causa("morte", [a], _texto_aresta(a) + "   (perde população por conta própria)"))
                else:
                    causas[v].append(Causa("diferenciacao", [a],
                                           _texto_aresta(a) + "   (v é consumida para gerar " + a.destino + ")"))

            fontes_v = [a for a in g.arestas_chegando(v)
                        if a.tipo in PRODUCAO and not (a.laco() and a.tipo == "-+")]
            if not fontes_v:
                causas[v].append(Causa("sem reposicao", [], v + " não recebe nenhuma fonte (nem auto-estímulo)"))
            for a in fontes_v:
                mortos = [s for s in _fontes(a) if s in E and s != v]
                if mortos:
                    causas[v].append(Causa("fonte extinta", [a],
                                           _texto_aresta(a) + "   (" + ", ".join(
                                               mortos) + " é extinguível, a fonte seca)"))
                else:
                    reduz = [s for s in _fontes(a) if s in R and s != v]
                    if reduz:
                        causas[v].append(Causa("fonte reduzivel", [a],
                                               _texto_aresta(a) + "   (" + ", ".join(
                                                   reduz) + " pode ser reduzida, a fonte enfraquece)"))

            if v in E and not causas[v]:
                causas[v].append(Causa("componente drenada", [],
                                       "faz parte de {" + ", ".join(
                                           sorted(comp[v])) + "}, que só troca massa internamente e tem dreno"))

        for a in _inibicoes(g, v):
            causas[v].append(Causa("inibicao", [a], _texto_aresta(a) + "   (" + a.origem + " inibe " + v + ")"))

    # Loops de inibição: ciclo só de "-" entre variáveis distintas (exclusão mútua)
    for c in g.ciclos():
        if len(c) >= 2 and all(a.tipo == "-" for a in c):
            texto = g.caminho_texto(c)
            for a in c:
                causas[a.origem].append(Causa("loop de inibicao", c, texto))
    return causas

def classificar_extinsao(g: Grafo) -> dict[str, Classificacao]:
    E = _extintas(g)
    R = _reduziveis(g, E)
    causas = loops_de_eleminacao(g)
    resultado = {}
    for v in g.vertices:
        if v in E:
            classe = "extinguivel"
        elif v in R:
            classe = "reduzivel"
        else:
            classe = "persistente"
        resultado[v] = Classificacao(v, classe, causas[v])
    return resultado
import sys
import json

import numpy as np

import runge_kutta
from gerador_edos import gera_sistema, para_texto, validar
from grafo import Grafo, titulo
from analise import (
    efeitos_nocaute,
    classificar_crescimento_infinito,
    loops_de_crescimento,
    classificar_extinsao,
    loops_de_eleminacao,
    calcular_metrica_influencia,
    calcular_maior_influencia,
)
from runge_kutta import construir_ode, solveSystem

DELTA_TEMPO = 0.1
TEMPO_FINAL = 100

def carregar_constantes(caminho):
    arquivo = open(caminho)
    constantes = json.load(arquivo)
    arquivo.close()
    return constantes

def mostrar_causas(causas):
    if not causas:
        print("      (nenhuma)")
    for c in causas:
        print("      [" + c.tipo + "] " + c.texto)


def questao1(g):
    titulo("QUESTÃO 1 - EFEITOS DO NOCAUTE")
    relatorios = efeitos_nocaute(g)
    for v in g.vertices:
        print(relatorios[v].texto)
        print()


def questao2(g):
    titulo("QUESTÃO 2 - CRESCIMENTO INDEFINIDO")
    classes = classificar_crescimento_infinito(g)
    for v in g.vertices:
        print("  " + v + ": " + classes[v].classe)


def questao3(g):
    titulo("QUESTÃO 3 - LOOPS QUE SUSTENTAM O CRESCIMENTO")
    causas = loops_de_crescimento(g)
    for v in g.vertices:
        print("  " + v + ":")
        mostrar_causas(causas[v])


def questao4(g):
    titulo("QUESTÃO 4 - EXTINÇÃO")
    classes = classificar_extinsao(g)
    for v in g.vertices:
        print("  " + v + ": " + classes[v].classe)


def questao5(g):
    titulo("QUESTÃO 5 - CAMINHOS DE ELIMINAÇÃO")
    causas = loops_de_eleminacao(g)
    for v in g.vertices:
        print("  " + v + ":")
        mostrar_causas(causas[v])


def desafio1(g):
    titulo("DESAFIO 1 - POPULAÇÃO MAIS INFLUENTE")
    influencia = calcular_metrica_influencia(g)
    for v in g.vertices:
        print("  " + v + ": " + str(influencia[v]))
    print()
    for v, valor in calcular_maior_influencia(influencia):
        print("  Mais influente: " + v + " (" + str(valor) + ")")

def desafio2(g, constantes):
    titulo("DESAFIO 2 - GERAÇÃO DE EDOS")
    condicoes_iniciais = constantes["condicoes_iniciais"]
    k = constantes["constantes"]
    sistema = gera_sistema(g, k, condicoes_iniciais)
    print(para_texto(sistema))
    validar(sistema)
    ode = construir_ode(sistema)
    time = np.arange(0, TEMPO_FINAL+DELTA_TEMPO, DELTA_TEMPO)
    y0 = [sistema.condicoes_iniciais[v] for v in sistema.variaveis]

    resultado = solveSystem(ode, time, DELTA_TEMPO, y0, "rk4")

    runge_kutta.save(time, resultado, sistema.variaveis)
    runge_kutta.plot(time, resultado, sistema.variaveis)
    print("Resultados gerados")


def main():
    if len(sys.argv) != 3:
        print("uso: python main.py <grafo.json> <constantes.json>")
        sys.exit(1)
    caminho_grafo = sys.argv[1]
    caminho_constantes = sys.argv[2]

    g = Grafo()
    g.carregar_json(caminho_grafo)
    constantes = carregar_constantes(caminho_constantes)

    titulo("GRAFO")
    g.mostrar()

    titulo("CONSTANTES")
    for nome in constantes:
        print(" " + nome + " = " + str(constantes[nome]))

    questao1(g)
    questao2(g)
    questao3(g)
    questao4(g)
    questao5(g)
    desafio1(g)
    desafio2(g, constantes)

if __name__ == "__main__":
    main()
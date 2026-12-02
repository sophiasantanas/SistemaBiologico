"""
    Passe um SistemaEDO para o construir_ode, essa função é uma camada de tradução para o gerador
    funcionar com a função do xandão. Ela cria uma função com todos os parametros necessários.

    Obs.: Os parametros ainda precisam ser fornecidos para a criação do sistema em gera_sistema()
    de gerador_edos.py.

    Passe a função retornada para solveSystem e depois é só salvar e plotar.
"""
 
import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
 
# ---------------------------------------------------------------- ODE
def construir_ode(sistema):
    """
    Transforma o SistemaEDO em uma função f(t, u, constants) compatível com rk4/euler.
    Tudo que dá pra resolver antes da simulação (índices, valores das constantes)
    é resolvido aqui, para o laço de integração ficar rápido.
    """
    idx = {v: i for i, v in enumerate(sistema.variaveis)}
    p = sistema.parametros
 
    # cada termo vira: (eq, sinal, rate, [idx fatores], [idx pos], [(K, idx neg)])
    termos = []
    for eq in sistema.equacoes:
        for t in eq.termos:
            termos.append((
                idx[eq.variavel],
                t.sinal,
                p[t.rate],
                [idx[v] for v in t.fatores],
                [idx[v] for v in t.pos],
                [(p[k], idx[n]) for n, k in t.neg.items()],
            ))
 
    def ode_system(t, u, constants=None):
        du = np.zeros(len(u))
        for eq, sinal, rate, fatores, pos, neg in termos:
            valor = sinal * rate
            for i in fatores:
                valor *= u[i]
            for i in pos:
                valor *= u[i]
            for K, i in neg:
                valor /= (1.0 + K * u[i])
            du[eq] += valor
        return du
 
    return ode_system
 
 
def rk4(f, tk, _uk, _dt=0.01, **kwargs):
    """
    single-step fourth-order numerical integration (RK4) method
    f: system of first order ODEs
    tk: current time step
    _uk: current state vector [y1, y2, y3, ...]
    _dt: discrete time step size
    **kwargs: additional parameters for ODE system
    returns: y evaluated at time k+1
    """
    # evaluate derivative at several stages within time interval
    k1 = f(tk, _uk, **kwargs)
    k2 = f(tk + _dt / 2, _uk + (k1 * (_dt / 2)), **kwargs)
    k3 = f(tk + _dt / 2, _uk + (k2 * (_dt / 2)), **kwargs)
    k4 = f(tk + _dt, _uk + (k3 * _dt), **kwargs)
 
    # return an average of the derivative over tk, tk + dt
    return _uk + (_dt / 6) * (k1 + (2 * k2) + (2 * k3) + k4)
 
def euler(f, tk, _uk, _dt=0.001, **kwargs):
    """
    single-step explicit method
    func: system of first order ODEs
    tk: current time step
    _uk: current state vector [y1, y2, y3, ...]
    _dt: discrete time step size
    **kwargs: additional parameters for ODE system
    returns: y evaluated at time k+1
    """
    derivada = f(tk, _uk, **kwargs)
    print(derivada)
    return _uk + _dt*derivada
 
def solveSystem(f, time, dt, y0, method="rk4"):
    passo = rk4 if method == "rk4" else euler
    yk = np.array(y0, dtype=float)
    state = []
    for t in time:
        state.append(yk)
        yk = passo(f, t, yk, dt)
    return np.array(state)

def save(time, state, names):
    df = pd.DataFrame(state, columns = names)
    df.insert(0, 'time', time)
    df.to_csv('results.csv', float_format='%.5f', sep=',')

def plot(time, state, names):
    fig, ax = plt.subplots()
    fig.set_size_inches(8, 6)
    for i in range(len(names)):
        ax.plot(time, state[:, i], label=names[i], linewidth='2')

    ax.set(xlabel='dias', ylabel='populacao')
    plt.legend(loc='best')
    fig.savefig('competicao.png', format='png')
    plt.show()


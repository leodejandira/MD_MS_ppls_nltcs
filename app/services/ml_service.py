import pandas as pd
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

def calcular_metricas_preditivas(usuario, promocoes, cursos, pulse, ferias_dias, qtd_atestados):
    hoje = pd.to_datetime('today', utc=True)
    
    if promocoes:
        df_promocoes = pd.DataFrame(promocoes)
        df_promocoes['data_alteracao'] = pd.to_datetime(df_promocoes['data_alteracao'])
        ultima_data = df_promocoes['data_alteracao'].max()
    else:
        ultima_data = pd.to_datetime(usuario.get('data_contratacao', hoje), utc=True)
    
    meses_no_cargo = (hoje - ultima_data).days / 30

    cursos_opcionais = sum(1 for c in cursos if c.get('obrigatorio') is False)
    atrasos_obrigatorios = sum(1 for c in cursos if c.get('obrigatorio') is True and c.get('concluido_no_prazo') is False)

    score_pulse = pulse.get('score_humor', 50) 

    turnover = 0
    if meses_no_cargo > 24: turnover += 30 
    if score_pulse <= 40: turnover += 40 
    if atrasos_obrigatorios > 0: turnover += (atrasos_obrigatorios * 10) 
    turnover = min(100, turnover)

    burnout = 0
    if ferias_dias < 10: burnout += 30  
    if qtd_atestados > 1: burnout += 30 
    if score_pulse <= 40: burnout += 40 
    burnout = min(100, burnout)

    promocao = 0
    if cursos_opcionais > 0: promocao += 30 
    if score_pulse >= 70: promocao += 30 
    if 12 < meses_no_cargo <= 36: promocao += 40 
    promocao = min(100, promocao)

    return {
        "risco_turnover": int(turnover),
        "risco_burnout": int(burnout),
        "chance_promocao": int(promocao),
        "metricas_base": {
            "meses_no_cargo": round(meses_no_cargo, 1),
            "cursos_opcionais": cursos_opcionais,
            "atrasos_cursos": atrasos_obrigatorios,
            "score_pulse": score_pulse,
            "saldo_ferias": ferias_dias,
            "qtd_atestados": qtd_atestados
        }
    }
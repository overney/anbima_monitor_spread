# -*- coding: utf-8 -*-
"""
Created on Wed Mar 19 10:12:38 2025

@author: governey
"""
import pandas as pd
import numpy as np
from dash import dash_table
import sys
sys.path.append(r"\\wcasrvnis\data\Investimentos\Overney\00_DEV\00_LIBRARY")
from interpolacoes import Nelson_Siegel_Svensson as NSS
from db_we import WEDB_mercado, WEDB_valfenda
from db_we_debentures import WEDB_DEBENTURE
from date_functions import day_count_fraction

mercado = WEDB_mercado()
valfenda = WEDB_valfenda()
debentures = WEDB_DEBENTURE()  

def resumo_papeis(tipo, agregador):
        
    papeis = debentures.papeis_por_indexador(tipo)
    taxas = debentures.get_taxas(papeis)
    # taxas.set_index('dt_comptc', inplace=True)
    # taxas.index = pd.to_datetime(taxas.index)
    # taxas = taxas.loc[pd.Timestamp.today().strftime('%Y-%m')]
    
    taxas_pvt = pd.pivot_table(taxas, values='vlr_taxa', index = 'dt_comptc', columns='cod_debenture')
    taxas_pvt.index = pd.to_datetime(taxas_pvt.index)
    
    data_report = taxas_pvt.index[-1].strftime('%Y-%m-%d')
    
    duration = debentures.get_durations(papeis)
    duration = pd.pivot_table(duration, values='vlr_duration', index = 'dt_comptc', columns='cod_debenture')
    duration = duration.iloc[-1].rename('Duration')
    
    diffs = resumo_precos(taxas_pvt).dropna(how='all')
    diffs.iloc[:,1:] = diffs.iloc[:,1:]*10000
    
    detalhes = debentures.detalhes_emissoes()
    detalhes_adicoes = detalhes[['cod_debenture','nm_empresa','nm_setor']]
    
    output = pd.merge(diffs, detalhes_adicoes, left_index=True, right_on='cod_debenture')
    output = pd.merge(output, duration, left_on='cod_debenture', right_index=True)
    
    output.set_index('cod_debenture',inplace=True)
    output = output[['nm_empresa','nm_setor','Duration']+list(diffs.columns)]
    
    output.iloc[:,2:] = output.iloc[:,2:].apply(pd.to_numeric)
    
    if agregador:        
        elementos_agregador = output[agregador].drop_duplicates().tolist()
        output_agregador = pd.DataFrame(index = elementos_agregador, columns = diffs.columns)
        
        for elemento in output_agregador.index:
            temp = output[output[agregador] == elemento]
            output_agregador.loc[elemento] = temp.iloc[:,2:].mean()
            
        output_agregador.columns = ['Avg. '+x for x in diffs.columns]
        output_agregador = output_agregador.reset_index()
        
        output_agregador = output_agregador.rename(columns={'index':f'Data:{data_report}'})
        
        return output_agregador
    else:    
        return output.reset_index()
    
def resumo_precos(df: pd.DataFrame) -> pd.DataFrame:

    df = df.sort_index()
    today = df.index[-1]

    # Último preço
    ultimo = df.iloc[-1]

    # --- Diferença diária ---
    if len(df) > 1:
        diff_dia = ultimo - df.iloc[-2]
    else:
        diff_dia = pd.Series(0, index=df.columns)

    # --- Diferença semanal (última sexta-feira anterior) ---
    # Última sexta-feira antes da data atual
    semana_anterior = (today - pd.offsets.Week(weekday=4)).normalize()  # sexta passada
    # Pega o último preço disponível antes ou igual a essa sexta
    semana_ref = df.loc[df.index <= semana_anterior].iloc[-1] if any(df.index <= semana_anterior) else df.iloc[0]
    diff_semana = ultimo - semana_ref

   
    mes_anterior = (today - pd.offsets.MonthBegin(1)).normalize()
    mes_ref = df.loc[df.index < mes_anterior].iloc[-1] if any(df.index < mes_anterior) else df.iloc[0]
    diff_mes = ultimo - mes_ref
    
    ano_anterior = (today - pd.offsets.YearBegin(1)).normalize()
    ano_ref = df.loc[df.index < ano_anterior].iloc[-1] if any(df.index < ano_anterior) else df.iloc[0]
    diff_ano = ultimo - ano_ref
    
    diff_1m = df.iloc[-1] - df.iloc[-22,:] if len(df) > 21 else pd.Series(0, index=df.columns)
    diff_3m = df.iloc[-1] - df.iloc[-64,:] if len(df) > 63 else pd.Series(0, index=df.columns)
    diff_6m = df.iloc[-1] - df.iloc[-127,:] if len(df) > 126 else pd.Series(0, index=df.columns)
    diff_9m = df.iloc[-1] - df.iloc[-253,:] if len(df) > 252 else pd.Series(0, index=df.columns)
    diff_12m = df.iloc[-1] - df.iloc[-505,:] if len(df) > 504 else pd.Series(0, index=df.columns)
    
   
    resumo = pd.DataFrame({
        'Name': df.columns,
        'Last Yield': ultimo.values,
        'Day(bps)': diff_dia.values,
        'Week(bps)': diff_semana.values,
        'Month(bps)': diff_mes.values,
        'Year(bps)':diff_ano,
        '1M(bps)':diff_1m,
        '3M(bps)':diff_3m,
        '6M(bps)':diff_6m,
        '9M(bps)':diff_9m,
        '1Yr(bps)':diff_12m
    })
    
    resumo.set_index('Name', inplace=True)
    
    return resumo 
    
def format_dash_table(df, table_id):
    """Gera um dash_table.DataTable formatado e ordenável para exibição de dados financeiros."""
    
    cols_bps = [x for x in df.columns if 'bps' in x]
    
    
    columns = [
        {
            "name": str(col),
            "id": str(col),
            "type": "numeric",
            "format": {"specifier": ".2%" if "Last Yield" in col else ".0f"}
        }
        for col in df.columns
    ]

 
    style_data_conditional = [
        {
            'if': {'filter_query': '{{{}}} < 0'.format(col), 'column_id': col},
            'color': '#27ae60', 
            'fontWeight': 'bold'
        } for col in cols_bps
    ] + [
        {
            'if': {'filter_query': '{{{}}} > 0'.format(col), 'column_id': col},
            'color': '#c0392b', 
            'fontWeight': 'bold'
        } for col in cols_bps
    ]

    return dash_table.DataTable(
        id=table_id,
        columns=columns,
        data=df.to_dict('records'),
        sort_action="native", 
        style_table={
            'overflowX': 'auto',
            'border': '1px solid #ddd',
            'borderRadius': '10px',
            'width': '100%',        
            'minWidth': '100%',     
            'margin': 'auto'
        },
        style_cell={
            'textAlign': 'center',
            'padding': '12px 18px',  
            'border': '1px solid #ddd',
            'minWidth': '80px', 'width': '120px', 'maxWidth': '200px',  # controla proporção
            'whiteSpace': 'normal'
        },
        style_header={
            'backgroundColor': '#2c3e50',
            'color': 'white',
            'fontWeight': 'bold',
            'fontSize': '14px',
            'padding': '12px'
        },
        style_data={
            'backgroundColor': 'white',
            'color': 'black',
            'fontSize': '13px'
        },
        style_data_conditional=style_data_conditional,
        style_as_list_view=True,
        css=[{
            'selector': 'tr:nth-child(even)',
            'rule': 'background-color: #f8f9fa;'
        }]
    )

def format_dash_table_ipa(df, table_id):
    
    columns = [
        {
            "name": str(col),
            "id": str(col),
            "type": "numeric",
            "format": {"specifier": ".2" if col == "Último" else ".0f"}
        }
        for col in df.columns
    ]
    
    style_data_conditional = []
    
    for col in df.columns:
        if "bps" in col:
            style_data_conditional += [
                {
                    'if': {'filter_query': '{{{}}} < 0'.format(col), 'column_id': col},
                    'color': '#27ae60',
                    'fontWeight': 'bold'
                },
                {
                    'if': {'filter_query': '{{{}}} > 0'.format(col), 'column_id': col},
                    'color': '#c0392b',
                    'fontWeight': 'bold'
                }
            ]
        elif pd.api.types.is_numeric_dtype(df[col]):
            style_data_conditional.append(
                {
                    'if': {'column_id': col},
                    'color': 'black',
                    'fontWeight': 'bold'
                }
            )
    
    return dash_table.DataTable(
        id=table_id,
        columns=columns,
        data=df.to_dict('records'),
        # row_selectable='single',
        style_table={'overflowX': 'auto', 'border': '1px solid #ddd', 'borderRadius': '10px'},
        style_cell={'textAlign': 'center', 'padding': '10px', 'border': '1px solid #ddd'},
        style_header={'backgroundColor': '#2c3e50', 'color': 'white', 'fontWeight': 'bold'},
        style_data={'backgroundColor': 'white', 'color': 'black'},
        style_data_conditional=style_data_conditional,
        style_as_list_view=True,
        # sort_action='native',
        # page_action='none',###
        css=[{
            'selector': 'tr:nth-child(even)',
            'rule': 'background-color: #f2f2f2;'
        }]
    )

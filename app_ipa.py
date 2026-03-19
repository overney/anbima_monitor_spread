# -*- coding: utf-8 -*-
"""
Created on Mon Apr 14 16:36:28 2025

@author: governey
"""

# import sys
# sys.path.append(r"\\wcasrvnis\data\Investimentos\Overney\00_DEV\00_LIBRARY")

import dash

from dash import dcc, html, Input, Output, State, dash_table
import dash_bootstrap_components as dbc
import pandas as pd
    
import funcoes_ida_gerenciador as fnc_ida
from werkzeug.security import check_password_hash

from db_we import WEDB_mercado, WEDB_valfenda
mercado = WEDB_mercado()
valfenda = WEDB_valfenda()


def validar_usuario_bd(usuario, senha):
    df = mercado.get_tabela('cfg_usuarios_dash_ipa')  # ou valfenda se for lá
    usuario_info = df[df['usuario'] == usuario]

    if not usuario_info.empty:
        senha_bd = usuario_info['senha_hash'].values[0] 
        if check_password_hash(senha_bd, senha):
            nome_completo = usuario_info['nm_usuario'].values[0]
            return True, nome_completo

    return False, None

def create_modal_table(df):
    return dash_table.DataTable(
        columns=[{"name": col, "id": col} for col in df.columns],
        data=df.to_dict("records"),
        style_table={"overflowX": "auto"},
        style_cell={"textAlign": "left", "padding": "10px"},
        style_header={"backgroundColor": "#2c3e50", "color": "white", "fontWeight": "bold"},
        style_data={"backgroundColor": "white", "color": "black"},
    )

def get_options(df):
    if isinstance(df, pd.DataFrame):
        options = [{'label': str(value), 'value': str(value)} for value in df.iloc[:, 0].unique()]
    if isinstance(df, list):
        options = [{'label': str(value), 'value': str(value)} for value in df]
    return options

def criar_tabela_output(data, officer):
    # Define os nomes das colunas da debênture
    colunas_debenture = [
        'Coluna', 'Risco', 'Indexador', 'Preço', 'Spread (Bps)', 'Vencimento',
        'Duration', 'Volume', 'Taxa Emissão', 'Taxa Mês (bps)', 'Taxa Ano (bps)',
        'Taxa 12M (bps)', 'Taxa 24M (bps)', 'Taxa 36M (bps)', 'Spread Mês (bps)',
        'Spread Ano (bps)', 'Spread 12M (bps)', 'Spread 24M (bps)', 'Spread 36M (bps)',
        'Emissão', 'Spread Emissão', 'Data'
    ]

    debenture_raw = mercado.get_tabela('deb_tb_relatorio_ipa_debenture').iloc[:, 1:]
    debenture_raw.columns = colunas_debenture

    # Extrai data da tabela
    data_deb = debenture_raw['Data'].iloc[0]
    debenture = debenture_raw.drop(columns='Data')

    # Carrega CRA
    cras = mercado.get_tabela('deb_tb_relatorio_ipa_crs').iloc[:, 1:]

    # Filtra os ativos por officer
    deb_filtrado = valfenda.base_tabela_deb_officer(data, officer)
    cra_filtrado = valfenda.base_tabela_cr_officer(data, officer)

    deb_filtrado = deb_filtrado.rename(columns={'sum': 'posicao'})
    cra_filtrado = cra_filtrado.rename(columns={'sum': 'posicao'})

    # Junta os dados filtrados com as tabelas de mercado
    deb_output = pd.merge(deb_filtrado, debenture, left_on='nome_ativo', right_on='Coluna', how='left')
    cra_output = pd.merge(cra_filtrado, cras, left_on='nome_ativo', right_on='ativo', how='left')
    
    
    # Seleciona colunas relevantes
    deb_output = deb_output[
        ['Coluna', 'Risco', 'Indexador', 'posicao', 'clientes', 'Preço', 'Spread (Bps)', 'Vencimento',
         'Duration', 'Volume', 'Taxa Emissão', 'Taxa Mês (bps)', 'Taxa Ano (bps)',
         'Taxa 12M (bps)', 'Taxa 24M (bps)', 'Taxa 36M (bps)', 'Spread Mês (bps)', 
         'Spread Ano (bps)', 'Spread 12M (bps)', 'Spread 24M (bps)', 'Spread 36M (bps)',
         'Emissão', 'Spread Emissão']
    ]

    cra_output = cra_output[
        ['ativo', 'isin', 'cetip', 'risco', 'posicao', 'clientes', 'indexador',
         'vencimento', 'taxa_emissao', 'volume_emissao']
    ]
    
    sum_deb = deb_output['posicao'].sum()
    sum_cra = cra_output['posicao'].sum()
    
    deb_output['posicao'] = deb_output['posicao'].apply(lambda x: f"{float(x) / 1e6:.2f}mm")
    cra_output['posicao'] = cra_output['posicao'].apply(lambda x: f"{float(x) / 1e6:.2f}mm")
    
    return deb_output, cra_output, data_deb, sum_deb, sum_cra

data_referencia = mercado.get_tabela('cfg_parametros_sistemas').loc[:,'dt_relatorio_ipas_base_valfenda'].iloc[0]

login_layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.H2("Login"),
            dbc.Input(id="input-username", placeholder="Usuário", type="text", className="mb-2"),
            dbc.Input(id="input-password", placeholder="Senha", type="password", className="mb-2"),
            dbc.Button("Entrar", id="login-button", color="primary", className="mb-2"),
            html.Div(id="login-message", style={"color": "red"})
        ], width=4)
    ], justify="center", align="center", style={"height": "100vh"})
])


app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
server = app.server


def main_layout():
    return html.Div([  # Troca para html.Div para ter mais controle sobre layout global
        # Sidebar fixa
        html.Div([
            html.H2("Dashboard"),
            html.Hr(),
            html.H3("Responsável"),
            dcc.Dropdown(
                id='dropdown-officer',
                options=get_options(list(valfenda.get_officers()['responsavel'])),
                placeholder='Selecione um responsável',
                multi=False,
                value=None
            ),
        ], style={
            "position": "fixed",
            "top": 0,
            "left": 0,
            "bottom": 0,
            "width": "250px",  # Define largura fixa
            "height": "100vh",
            "overflowY": "auto",
            "backgroundColor": "#f8f9fa",
            "padding": "20px",
            "borderRight": "1px solid #ccc",
            "zIndex": 1000
        }),
    
        # Conteúdo principal
        html.Div([
            dbc.Container([
                html.Div(
                    [
                        html.H2(id='ipa-header'),
                        # html.Button("Download CSV", id="btn_csv_tabela_ipas"),
                        # dcc.Download(id="download-tabelas_ipas-csv"),        
                    ],
                    style={'display': 'flex', 'justify-content': 'space-between', 'align-items': 'center'}
                ),
                html.H3("*Spread Over sobre papel sintêtico de duration similar"),
                html.Hr(),
                fnc_ida.format_dash_table_ipa(criar_tabela_output(data_referencia,None)[0], 'tabela-ipa-deb'),
                html.Hr(),
                html.Div(
                    [
                        html.H2(id="cr-header"),
                        # html.Button("Download CSV", id="btn_csv_tabela_cras_ipas"),
                        # dcc.Download(id="download-tabelas_ipas_cras-csv"),        
                    ],
                    style={'display': 'flex', 'justify-content': 'space-between', 'align-items': 'center'}
                ),
                fnc_ida.format_dash_table_ipa(criar_tabela_output(data_referencia,None)[1], 'tabela-ipa-cra'),
                dbc.Modal(
                    [
                        dbc.ModalHeader(id='modal-header-deb'),
                        dbc.ModalBody(id='modal-body-deb'),
                        dbc.ModalFooter(
                            dbc.Button("Fechar", id="close-deb", className="ms-auto", n_clicks=0)
                        ),
                    ],
                    id="modal-deb",
                    is_open=False,
                ),
                dbc.Modal(
                    [
                        dbc.ModalHeader(id='modal-header-cra'),
                        dbc.ModalBody(id='modal-body-cra'),
                        dbc.ModalFooter(
                            dbc.Button("Fechar", id="close-cra", className="ms-auto", n_clicks=0)
                        ),
                    ],
                    id="modal-cra",
                    is_open=False,
                )
            ], fluid=True)
        ], style={
            "marginLeft": "250px",  # Compensando o espaço da sidebar
            "padding": "20px",
            "width": "calc(100% - 250px)",  # Ocupa o restante da tela
            "position": "relative"
        })
    ])


app.layout = html.Div([
    dcc.Store(id='store-auth', data={'authenticated': False}),
    html.Div(id='page-content')
])


@app.callback(
    Output('page-content', 'children'),
    Input('store-auth', 'data')
)
def display_page(auth_data):
    if auth_data.get('authenticated'):
        return main_layout()
    return login_layout

# Autenticação simples via banco
@app.callback(
    Output('store-auth', 'data'),
    Output('login-message', 'children'),
    Input('login-button', 'n_clicks'),
    State('input-username', 'value'),
    State('input-password', 'value'),
    prevent_initial_call=True
)
def login(n, username, password):
    if validar_usuario_bd(username, password):
        return {'authenticated': True}, ""
    else:
        return {'authenticated': False}, "Usuário ou senha inválidos"

@app.callback(
    Output("tabela-ipa-deb", "data"),
    Output("tabela-ipa-cra", "data"),
    Output("ipa-header",'children'),
    Output("cr-header",'children'),
    Input("dropdown-officer", "value")
)
def atualizar_tabelas(responsaveis_selecionados):
    # Se nada for selecionado, mostra tudo
    
    result =  criar_tabela_output(data_referencia,responsaveis_selecionados)

    return result[0].to_dict('records'),result[1].to_dict('records'), f"Resumo Performance Debêntures - IPAs - {result[2]} - Total: {float(result[3]) / 1e6:.2f}mm", f"CRI's e CRA's - IPAs - Total: {float(result[4]) / 1e6:.2f}mm"
        
###############################################################################

@app.callback(
    Output("modal-deb", "is_open"),
    Output("modal-body-deb", "children"),
    Output("modal-header-deb","children"),
    Input("tabela-ipa-deb", "active_cell"),
    Input("close-deb", "n_clicks"),
    State("modal-deb", "is_open"),
    State("tabela-ipa-deb", "data"),
    Input("dropdown-officer", "value")
)
def show_modal_on_cell_click_deb(active_cell, n_close, is_open, table_data, officer):
    ctx = dash.callback_context

    if not ctx.triggered:
        return is_open, "", ""

    triggered_id = ctx.triggered[0]['prop_id'].split('.')[0]

    if triggered_id == "tabela-ipa-deb" and active_cell:
        row_index = active_cell['row']
        first_col_value = table_data[row_index]["Coluna"]
        
        df = valfenda.get_clientes_aplicados_papel_officer(officer,first_col_value,data_referencia)
        df['posicao'] = df['posicao'].apply(lambda x: "{:,.2f}".format(x))
        
        return True, create_modal_table(df), f'Clientes: Ativo - {first_col_value}'

    elif triggered_id == "close-deb":
        return False, "",''

    return is_open, "", ""


@app.callback(
    Output("modal-cra", "is_open"),
    Output("modal-body-cra", "children"),
    Output("modal-header-cra","children"),
    Input("tabela-ipa-cra", "active_cell"),
    Input("close-cra", "n_clicks"),
    State("modal-cra", "is_open"),
    State("tabela-ipa-cra", "data"),
    Input("dropdown-officer", "value")
)
def show_modal_on_cell_click_cra(active_cell, n_close, is_open, table_data, officer):
    ctx = dash.callback_context

    if not ctx.triggered:
        return is_open, "", ""

    triggered_id = ctx.triggered[0]['prop_id'].split('.')[0]

    if triggered_id == "tabela-ipa-cra" and active_cell:
        row_index = active_cell['row']
        first_col_value = table_data[row_index]["ativo"]        
        
        df = valfenda.get_clientes_aplicados_papel_officer(officer,first_col_value,data_referencia)
        df['posicao'] = df['posicao'].apply(lambda x: "{:,.2f}".format(x))
        
        return True, create_modal_table(df), f'Clientes: Ativo - {first_col_value}'

    elif triggered_id == "close-cra":
        return False, "",''

    return is_open, "", ""
    
if __name__ == '__main__':
    app.run_server(debug=True)
    
    


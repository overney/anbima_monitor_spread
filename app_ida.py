import sys
sys.path.append(r"\\wcasrvnis\data\Investimentos\Overney\00_DEV\00_LIBRARY")

import dash

from dash import dcc, html, Input, Output, State, dash_table
import dash_bootstrap_components as dbc
import pandas as pd
    
import funcoes_ida_gerenciador as fnc_ida
import graficos as gr

from db_we import WEDB_mercado
from db_we_debentures import WEDB_DEBENTURE
mercado = WEDB_mercado()
debentures = WEDB_DEBENTURE()

def get_options(df):
    if isinstance(df, pd.DataFrame):
        options = [{'label': str(value), 'value': str(value)} for value in df.iloc[:, 0].unique()]
    if isinstance(df, list):
        options = [{'label': str(value), 'value': str(value)} for value in df]
    return options

app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
server = app.server

app.layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.H2("ANBIMA IDA - Dashboard"),
            html.Hr(),
            html.H3("TIPO DE INDEXADOR"),
            dcc.Dropdown(
                id='dropdown-ida',
                options=[{'label':'DI+','value':'DI'},
                         {'label':'IPCA+','value':'IPCA'}],
                placeholder='Filtre por IDA',
                multi=False,
                value = 'DI'
            ),
            html.Hr(),
            html.H3("Agregar por:"),
            dcc.Dropdown(
                id='dropdown-agregador',
                options=[{'label':'Nome','value':'nm_empresa'},
                         {'label':'Setor','value':'nm_setor'}],
                placeholder='Selecione agregador',
                multi=False,
                value = None
            ),
            html.Hr(),
            dbc.Checklist(
                options=[{"label": "Contribuição", "value": 1}],
                value=[1],  
                id="switch-contribuicao",
                switch=True
            ),  
            html.Hr(),
            dbc.Nav([
                dbc.NavLink("Resumo Diário", href="/daily_table", active="exact"),
            ], vertical=True, pills=True),
        ], width=2, className="bg-light p-3"),
        
        dbc.Col([
            dcc.Location(id="url"),
            html.Div(id="page-content")
        ], width=10),
    ])
], fluid=True)

def create_daily_table(ida, agregador):
    tabela = fnc_ida.resumo_papeis(ida, agregador)
    
    tabela_dash = fnc_ida.format_dash_table(tabela, 'tabela-resumo')
    
    if isinstance(tabela_dash, dash_table.DataTable):
        tabela_dash.style_table = {
            'width': '100%',
            'overflowX': 'auto'
        }
        tabela_dash.style_cell = {
            'minWidth': '120px',
            'maxWidth': '250px',
            'whiteSpace': 'normal',
            'textAlign': 'center'
        }
        tabela_dash.sort_action = "native"   
        tabela_dash.page_action = "native"   

    return html.Div(
        [
            html.Div(
                [
                    html.H2(f"Resumo Diário - {ida}", style={'marginBottom': '10px'}),
                    html.Button("Download CSV", id="btn_csv_tabela", className="btn btn-primary"),
                    dcc.Download(id="download-tabelas_daily-csv"),        
                ],
                style={
                    'display': 'flex',
                    'justifyContent': 'space-between',
                    'alignItems': 'center',
                    'marginBottom': '10px'
                }
            ),
            html.Hr(),
            html.Div(
                tabela_dash,
                style={
                    'width': '100%',
                    'height': 'calc(100vh - 200px)',  
                    'overflowY': 'auto',
                    'padding': '10px'
                }
            )
        ],
        style={'width': '100%', 'padding': '10px'}
    )
    
    indice = fnc_ida.motor_calculo_ida(ida, 'indice')
    setores = fnc_ida.motor_calculo_ida(ida,
                                        'indice',
                                        setor_map=fnc_ida.build_map('nm_setor'), 
                                        agregar_setor=True)
    
    num_colunas = len(setores.columns)
    num_linhas = num_colunas // 2 + (num_colunas % 2)

    colunas_graphs = []
    for i in range(0, num_colunas, 2):
        col1 = setores.columns[i]
        fig1 = gr.plot_multiple_lines(setores[col1], col1)  # Exemplo de gráfico para a primeira coluna
        col2 = setores.columns[i + 1] if i + 1 < num_colunas else None
        fig2 = gr.plot_multiple_lines(setores[col2], col2) if col2 else setores.empty_figure()  # Exemplo para a segunda coluna (caso haja)

        # Adicionando as duas colunas de gráficos em uma linha
        colunas_graphs.append(
            dbc.Row([
                dbc.Col(dcc.Graph(figure=fig1), width=6),
                dbc.Col(dcc.Graph(figure=fig2), width=6)
            ])
        )
    
    if ida is not None:
        fig = gr.plot_multiple_lines(indice, f'Taxa ponderada IDA-{ida}')
    else:
        fig = gr.empty_figure()
        
    
    return dbc.Container([
        dbc.Row([
            dbc.Col(dcc.Graph(figure=fig), width=12),
        ]),
        *colunas_graphs
    ])

@app.callback(
    Output("page-content", "children"),
    [Input("url", "pathname"),
     Input("dropdown-ida", "value"),
     Input("switch-contribuicao", "value"),
     Input('dropdown-agregador', 'value')]
)
def display_page(pathname, ida, contribuicao, agregador):
    if pathname == '/daily_table':
        print(agregador)
        return create_daily_table(ida, agregador)

# Callback para download do CSV
@app.callback(
    Output("download-tabelas_daily-csv", "data"),
    Input("btn_csv_tabela", "n_clicks"),
    [State("dropdown-ida", "value"),
     State('dropdown-agregador', 'value')],
    prevent_initial_call=True
)
def download_csv(n_clicks, ida, agregador):
    if n_clicks:
        # Gera novamente a tabela com os mesmos parâmetros
        tabela = fnc_ida.resumo_papeis(ida, None)
        
        # Define o nome do arquivo
        nome_arquivo = f"resumo_diario_{ida}_{agregador if agregador else 'sem_agregador'}.csv"
        
        # Retorna o CSV para download
        return dcc.send_data_frame(tabela.to_csv, nome_arquivo, index=False)
    
if __name__ == '__main__':
    try:
        app.run_server(debug=False, dev_tools_ui=False, port=8052)
    except:
        app.run(debug=False, dev_tools_ui=False, port=8052)
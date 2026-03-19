# -*- coding: utf-8 -*-
"""
Created on Thu Apr 17 09:42:21 2025

@author: governey
"""

import dash
from dash import html, dcc, Input, Output, State
import dash_bootstrap_components as dbc
from auth import check_credentials
import flask

app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP], suppress_callback_exceptions=True)
server = app.server

app.layout = dbc.Container([
    dbc.Row([
        dbc.Col([
            html.H2("Login"),
            dbc.Input(id="username", placeholder="Usuário", type="text", className="mb-2"),
            dbc.Input(id="password", placeholder="Senha", type="password", className="mb-2"),
            dbc.Button("Entrar", id="login-button", color="primary", className="mb-2"),
            html.Div(id="login-alert", className="text-danger"),
            dcc.Location(id="url", refresh=True)
        ], width=4)
    ], justify="center", align="center", className="vh-100")
])

@app.callback(
    Output("url", "pathname"),
    Output("login-alert", "children"),
    Input("login-button", "n_clicks"),
    State("username", "value"),
    State("password", "value"),
    prevent_initial_call=True
)
def login(n_clicks, username, password):
    if check_credentials(username, password):
        flask.session['user'] = username  # Armazena na sessão
        return "/app", ""
    return dash.no_update, "Usuário ou senha inválidos."

if __name__ == "__main__":
    app.run_server(debug=True)
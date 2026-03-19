# -*- coding: utf-8 -*-
"""
Created on Thu Feb 27 18:16:58 2025

@author: governey
"""

import plotly.graph_objects as go
import plotly.express as px
import numpy as np
import pandas as pd


def empty_figure():
    return go.Figure()

def plot_correlation(corr, title, bench=False):
    
    mask = np.zeros_like(corr, dtype=bool)
    mask[np.triu_indices_from(mask)] = True
    
    df_corr_viz = corr.mask(mask).dropna(how='all').dropna(axis=1, how='all')
    fig = px.imshow(df_corr_viz, text_auto=True)
    
    return fig


def plot_multiple_lines(df, title, inception=False, bench=False):

    fig = go.Figure()
    
    df_plot = df.copy()
    if isinstance(df_plot, pd.Series):
        df_plot = df_plot.to_frame()
    
    if inception:
        df_plot = df_plot.dropna()
    
    df_plot = df_plot.dropna(how='all')
        
    for col in df_plot.columns:
        if bench and col == df_plot.columns[-1]:
            fig.add_trace(go.Scatter(
                x=df_plot.index,
                y=df_plot[col],
                mode='lines',
                name=f'{col}',
                line=dict(shape='spline',
                          width=2.5,
                          color='black',
                          dash='dash')
                ))                 
        else:
            fig.add_trace(go.Scatter(
                x=df_plot.index,
                y=df_plot[col],
                mode='lines',
                name=f'{col}',
                line=dict(shape='spline',
                          width=2.5)
            ))
        
    fig.update_layout(
        title=dict(
            text=title,
            font=dict(size=20, family='Arial', color='black'),
            x=0.5,  # Centraliza o título
            xanchor='center'
            ),
        
        xaxis=dict(
            title='Data',
            gridcolor='lightgray',
            gridwidth=1.2,
            tickformat='%Y-%m'),
        
        yaxis=dict(
            title='Taxa',
            gridcolor='lightgray',
            gridwidth=1.2,
            tickformat='.0%'),
        
        template='plotly_white',
        
        legend=dict(
            title='Séries',
            font=dict(size=12),
            orientation='h',
            x=0.5,
            xanchor='center',
            y=-0.2))
    
    return fig
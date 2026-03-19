import sys
sys.path.append(r"\\wcasrvnis\data\Investimentos\Overney\00_DEV\00_LIBRARY")

import pandas as pd
import numpy as np

from db_we_debentures import WEDB_DEBENTURE
import seaborn as sns
import matplotlib.pyplot as plt
import win32com.client as win32
import tempfile
import os

def calculating_metric(taxas, duration):
    
    diff_yield = taxas.ffill().diff()
    last_dt = diff_yield.index[-1]
    mes = pd.to_datetime(last_dt).strftime('%m/%Y')
    ano = pd.to_datetime(last_dt).strftime('%Y')
    
    dados = {}
    
    mapa_indexador = DEBENTURES.build_map('Indexador')
    mapa_setor = DEBENTURES.build_map('Setor')   
    
    for c in taxas:
        
        result = {'Indexador': mapa_indexador[c],
                  'Setor': mapa_setor[c],
                  'Taxa (%)': taxas.loc[last_dt,c],
                  'Duration': duration.loc[last_dt,c],
                  'Dia DTS (bps)': diff_yield.loc[last_dt,c] * duration.loc[last_dt,c] * 10000,
                  'Dia (bps)': diff_yield.loc[last_dt,c] * 10000,
                  'Mês (bps)': diff_yield.loc[mes,c].sum() * 10000,
                  'Ano (bps)': diff_yield.loc[ano,c].sum() * 10000,
                  '6M (bps)': diff_yield.iloc[-252:].loc[:,c].sum() * 10000 if len(diff_yield.iloc[-126:].loc[:,c].dropna()) >= 126 else np.nan,
                  '12M (bps)': diff_yield.iloc[-252:].loc[:,c].sum() * 10000 if len(diff_yield.iloc[-252:].loc[:,c].dropna()) >= 252 else np.nan,
                  '24M (bps)': diff_yield.iloc[-504:].loc[:,c].sum() * 10000 if len(diff_yield.iloc[-504:].loc[:,c].dropna()) >= 504 else np.nan}
        
        dados[c] = result
    
        
    resposta = pd.DataFrame(dados).T
    resposta = resposta.dropna(subset='Dia DTS (bps)')
    
    return resposta

def plot_boxplots_relatorio(df: pd.DataFrame, titulo: str = "Distribuição das Variáveis"):
    """
    Plota boxplots para todas as colunas numéricas de um DataFrame, em uma única figura,
    com estética profissional para relatórios impressos (PDF, Word).
    
    Parâmetros:
    -----------
    df : pd.DataFrame
        DataFrame com colunas numéricas.
    titulo : str
        Título da figura.
    """
    # Seleciona apenas colunas numéricas
    df_numerico = df.select_dtypes(include='number')
    if df_numerico.empty:
        raise ValueError("O DataFrame não contém colunas numéricas para plotar boxplots.")

    # Converte para formato long (coluna 'Variável' e 'Valor')
    df_long = df_numerico.melt(var_name='Variável', value_name='Valor')

    # Estilo visual do seaborn
    sns.set(style="whitegrid", font_scale=1.2)
    palette = sns.color_palette("Set2", n_colors=len(df_numerico.columns))

    # Criar figura
    plt.figure(figsize=(12, 6))
    ax = sns.boxplot(x='Variável', y='Valor', data=df_long, palette=palette)

    # Título e labels
    ax.set_title(titulo, fontsize=16, fontweight='bold')
    ax.set_xlabel("Variáveis", fontsize=13)
    ax.set_ylabel("Valor", fontsize=13)

    # Estilo dos ticks
    ax.tick_params(axis='x', rotation=45)
    sns.despine(offset=10, trim=True)

    # Layout ajustado
    plt.tight_layout()
    plt.show()

def organiza_dataframe_para_impressao(df):
    
    classes = list(df['Indexador'].drop_duplicates())
    setor = list(df['Setor'].drop_duplicates())
    
    dict_result = {}
    for c in classes:
        setor_dict = {}
        for s in setor:
            dados = df[(df['Indexador'] == c) & (df['Setor'] == s)]['Dia DTS (bps)']
            if not dados.empty:
                setor_dict[s] = dados.mean()
        dict_result[c] = setor_dict
    
    df_printer = pd.DataFrame(index=setor, columns = classes)
    for k in dict_result.keys():
        df_printer.loc[:,k] = pd.Series(dict_result[k]).rename(k)
                
    return df_printer

def send_email_report(df_excel, df_printer, data):
    """
    Envia um email com:
    - Corpo do email contendo a tabela df_printer (em HTML).
    - Anexo com df_excel salvo como Excel (.xlsx).
    """

    def formatar_celula(x):
        if isinstance(x, (int, float)):
            return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
        return x

    df_printer_fmt = df_printer.copy()
    df_printer_fmt = df_printer_fmt.applymap(formatar_celula).fillna('')
    
    # Converte o DataFrame formatado para HTML (para corpo do e-mail)
    risk_report_html = df_printer_fmt.to_html(
        border=1,
        escape=False,
        justify='center',
    ).replace('style="text-align: right;"', 'style="text-align: center;"')

    # Corpo do e-mail
    corpo_email = f"""
        <p>Olá,</p>
        <p>Segue abaixo o relatório de Debêntures - Valor: Média do DTS por setor por categoria em BPS:</p>
        {risk_report_html}
        <p>Atenciosamente,<br>Overney</p>
    """

    # Cria arquivo Excel temporário
    with tempfile.NamedTemporaryFile(delete=False, suffix='.xlsx') as tmp_file:
        temp_excel_path = tmp_file.name
        df_excel.reset_index().to_excel(temp_excel_path, index=False)

    # Envia via Outlook
    outlook = win32.Dispatch('Outlook.Application')
    mail = outlook.CreateItem(0)

    mail.To = "investimentos@wecapital.com.br"
    # mail.To = "governey@wecapital.com.br"
    mail.Subject = f"Relatório de Debêntures - {data.strftime('%Y-%m-%d')}"
    mail.HTMLBody = corpo_email

    # Anexa o arquivo temporário
    mail.Attachments.Add(Source=temp_excel_path)

    # Envia
    mail.Send()

    # Remove o arquivo temporário após o envio
    os.remove(temp_excel_path)


DEBENTURES = WEDB_DEBENTURE()

taxas = DEBENTURES.get_taxas()
taxas = taxas.ffill()

papeis = list(taxas.iloc[-1].replace(0,np.nan).dropna().index)

taxas = taxas[papeis]
duration = DEBENTURES.get_durations(papeis=papeis)
duration_year = duration/252

taxas = taxas[[x for x in taxas.columns if x in duration_year.columns]]
duration_year = duration_year[taxas.columns]

result = calculating_metric(taxas, duration_year)
df_printer = organiza_dataframe_para_impressao(result).iloc[:,0:-1].dropna(how='all')
# send_email_report(result, round(df_printer,2).fillna(''), taxas.index[-1])




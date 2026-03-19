import sys
sys.path.append(r"\\wcasrvnis\data\Investimentos\Overney\00_DEV\00_LIBRARY")

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

import time
import pandas as pd
import random
import unicodedata

from db_we import WEDB_mercado

mercado = WEDB_mercado()

def iniciar_driver_camuflado():
    options = Options()
    # NÃO usar headless para evitar bloqueios
    # options.add_argument('--headless')  # Comente isso
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')

    # Camuflagem
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                         "AppleWebKit/537.36 (KHTML, like Gecko) "
                         "Chrome/115.0.0.0 Safari/537.36")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option('useAutomationExtension', False)

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

    # Remove o navigator.webdriver
    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": """
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """
    })

    return driver

def capturar_dados_debenture(codigo_debenture:list) -> dict:
    

    # Setup do navegador
    options = Options()
    # options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    driver = iniciar_driver_camuflado()
    wait = WebDriverWait(driver, 5)  # espera até 20 segundos

    def extrair_tabela(xpath):
        try:
            container = wait.until(EC.presence_of_element_located((By.XPATH, xpath)))
            divs = container.find_elements(By.XPATH, ".//div")
            dados = {}
            for div in divs:
                partes = div.text.split("\n")
                if len(partes) >= 2:
                    chave = partes[0].strip()
                    valor = partes[1].strip()
                    dados[chave] = valor
            df = pd.DataFrame(dados.items(), columns=["Campo", "Valor"])
            return df
        except Exception as e:
            print(f"Erro ao extrair dados da seção: {e}")
            return pd.DataFrame()
    
    df_caracteristicas_resp = {}
    df_informacoes_resp = {}
    
    for e in codigo_debenture:    
        try:
            url = f"https://data.anbima.com.br/debentures/{e}/caracteristicas"
            driver.get(url)
    
            # Espera ambas as seções
            xpath_caracteristicas = '//*[@id="root"]/main/div[3]/main/div/div[1]/article[1]/article/section/div'
            xpath_informacoes     = '//*[@id="root"]/main/div[3]/main/div/div[1]/article[2]/article/section/div'
    
            df_caracteristicas = extrair_tabela(xpath_caracteristicas)
            df_informacoes     = extrair_tabela(xpath_informacoes)
            
            df_caracteristicas_resp[e] = df_caracteristicas
            df_informacoes_resp[e] = df_informacoes
            time.sleep(random.uniform(2, 5))
            
        except:
            continue
        
    return {'caracteristicas':df_caracteristicas_resp,
            'informacoes':df_informacoes_resp}

def dict_de_dfs_para_df_unico(dicionario):
    registros = []

    for chave, df in dicionario.items():
        if not df.empty:
            linha = {'_origem': chave}
            for _, row in df.iterrows():
                campo = row['Campo']
                valor = row['Valor']
                linha[campo] = valor
            registros.append(linha)

    df_final = pd.DataFrame(registros).set_index('_origem')
    return df_final

def remover_acentos(texto: str) -> str:
    return ''.join(
        c for c in unicodedata.normalize('NFKD', texto)
        if not unicodedata.combining(c)
    )

def split_no_ultimo_espaco(df, coluna_original, col_a='col_a', col_b='col_b'):
    def dividir(texto):
        partes = texto.rsplit(" ", 1)  # rsplit = da direita
        if len(partes) == 2:
            return partes[0], partes[1]
        else:
            return texto, ""
        
    df[[col_a, col_b]] = df[coluna_original].apply(lambda x: pd.Series(dividir(x)))
    return df

def ajuste_insert_base_corrigida(carac_df, infor_df):
    
    c = carac_df.copy()
    i = infor_df.copy()
    
    c = split_no_ultimo_espaco(c, 'Remuneração', 'indexador', 'taxa')
    c['taxa'] = pd.to_numeric(c['taxa'].apply(lambda x: x.replace('%','').replace(',','.')))
    c['dt_emissao'] = c['Data da emissão']
    c['dt_vencimento'] = c['Data de vencimento']
    c['vlr_expressao'] = c['Expressão do papel'].apply(lambda x: x.replace(' dias',''))
    c['bol_incentivada_12431'] = c['Lei 12.431'].apply(lambda x: 1 if x=='Sim' else 0)
    c['qtd_emissao'] = pd.to_numeric(c['Quantidade da série na data de emissão'].apply(lambda x: x.replace('.','').replace('.','')))
    c['volume_emissao']  = pd.to_numeric(c['Volume da série na data de emissão'].apply(lambda x: x.replace('R$ ','').replace(',00','').replace('.','').replace(',','.')))
    c['vlr_nominal'] = pd.to_numeric(c['VNE (Valor nominal na emissão)'].apply(lambda x: x.replace('R$ ','').replace(',00','').replace('.','').replace(',','.')))
    c['qtd_mercado'] = pd.to_numeric(c['Quantidade em mercado na B3'].apply(lambda x: x.replace('.','').replace(',','.').replace('-','0')))
    
    i['txt_garantia'] = i['Garantia'].apply(lambda x: remover_acentos(x).capitalize())
    
    empresas = i[['CNPJ','Empresa','Setor']]
    empresas.columns = ['txt_cnpj','nm_empresa','nm_setor']
    empresas = empresas.drop_duplicates(subset='txt_cnpj')
    
    mercado.insert_upsert(empresas, 'deb_tb_empresas', ['txt_cnpj'])
    
    empresas_cod = mercado.get_tabela('deb_tb_empresas')
    mergered = pd.merge(c, i, left_index=True, right_index=True)
    mergered = pd.merge(mergered.reset_index(), empresas_cod, left_on='CNPJ', right_on='txt_cnpj')
    mergered.rename(columns={'_origem': 'cod_debenture'}, inplace=True)
    dados_insert = mergered[['cod_debenture', 'id_deb_tb_empresas',
           'txt_garantia', 'dt_emissao', 'dt_vencimento', 'indexador', 'taxa',
           'qtd_emissao', 'volume_emissao', 'vlr_nominal', 'qtd_mercado',
           'vlr_expressao', 'bol_incentivada_12431']]
    dados_insert['ipa'] = 0
    mercado.insert_upsert(dados_insert, 'deb_tb_emissoes_debentures', ['cod_debenture'])
    
    
debs = pd.read_excel(r"C:\Users\governey\Downloads\tts.xlsx")
debs = list(debs.iloc[:,0])   

resposta = capturar_dados_debenture(debs)

carac = dict_de_dfs_para_df_unico(resposta['caracteristicas'])
infor = dict_de_dfs_para_df_unico(resposta['informacoes'])
ajuste_insert_base_corrigida(carac,infor)


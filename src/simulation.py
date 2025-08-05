import simpy
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from IPython.display import display, HTML

# -------------------------------
# 1. Parâmetros dos cenários
# -------------------------------
scenario_parameters = {
    "Scenario 1": {"setup": 2.0, "painting": 1.5, "assembly": 1.1},
    "Scenario 2": {"setup": 1.0, "painting": 1.5, "assembly": 1.1},
    "Scenario 3": {"setup": 2.0, "painting": 1.3, "assembly": 1.1},
    "Scenario 4": {"setup": 2.0, "painting": 1.5, "assembly": 1.0},
    "Scenario 5": {"setup": 1.0, "painting": 1.3, "assembly": 1.0}
}

# -------------------------------
# 2. Função para registrar eventos
# -------------------------------
def log_event(event_log, product_id, event, time_ini, time_end, resource, scenario):
    event_log.append({
        'Product_id': product_id,
        'Machine_id': event,
        'Time_stamp_Ini': time_ini,
        'Time_stamp_Fim': time_end,
        'Simulated_time': time_end,
        'Resource': resource,
        'Cenario': scenario
    })

# -------------------------------
# 3. Classe da fábrica
# -------------------------------
class DroneFactory:
    def __init__(self, env):
        self.plastic = simpy.Container(env, capacity=1000, init=500)
        self.electronic = simpy.Container(env, capacity=100, init=100)
        self.first_body_buffer = simpy.Container(env, capacity=100, init=0)
        self.first_propeller_buffer = simpy.Container(env, capacity=100, init=0)
        self.second_body_buffer = simpy.Container(env, capacity=200, init=0)
        self.second_propeller_buffer = simpy.Container(env, capacity=200, init=0)
        self.dispatch = simpy.Container(env, capacity=500, init=0)

# -------------------------------
# 4. Processos de produção
# -------------------------------
def body_maker(env, factory, event_log, scenario):
    product_id = 1
    while True:
        start = env.now
        log_event(event_log, product_id, 'Start Body Making', start, None, 'body_maker', scenario)
        yield factory.plastic.get(1)
        yield env.timeout(1)
        yield factory.first_body_buffer.put(1)
        end = env.now
        log_event(event_log, product_id, 'End Body Making', start, end, 'body_maker', scenario)
        product_id += 1

def propeller_maker(env, factory, event_log, scenario):
    product_id = 1
    while True:
        start = env.now
        log_event(event_log, product_id, 'Start Propeller Making', start, None, 'propeller_maker', scenario)
        yield factory.plastic.get(1)
        yield env.timeout(1)
        yield factory.first_propeller_buffer.put(4)
        end = env.now
        log_event(event_log, product_id, 'End Propeller Making', start, end, 'propeller_maker', scenario)
        product_id += 1

def painter(env, factory, event_log, times, scenario):
    product_id = 1
    while True:
        start = env.now
        log_event(event_log, product_id, 'Start Painting', start, None, 'painter', scenario)
        yield factory.first_body_buffer.get(2)
        yield factory.first_propeller_buffer.get(8)
        yield env.timeout(times["painting"])
        yield factory.second_propeller_buffer.put(8)
        yield factory.second_body_buffer.put(2)
        end = env.now
        log_event(event_log, product_id, 'End Painting', start, end, 'painter', scenario)
        product_id += 1

def assembler(env, factory, event_log, times, scenario):
    product_id = 1
    while True:
        start = env.now
        log_event(event_log, product_id, 'Start Assembling', start, None, 'assembler', scenario)
        yield factory.second_propeller_buffer.get(4)
        yield factory.second_body_buffer.get(1)
        yield factory.electronic.get(1)
        yield env.timeout(times["assembly"])
        yield factory.dispatch.put(1)
        end = env.now
        log_event(event_log, product_id, 'End Assembling', start, end, 'assembler', scenario)
        product_id += 1

# -------------------------------
# 5. Execução por cenário
# -------------------------------
resultados_eventos = []
resultados_amostras = []

for scenario_name, times in scenario_parameters.items():
    print(f"\n🔹 {scenario_name} 🔹")

    event_log = []
    env = simpy.Environment()
    factory = DroneFactory(env)

    env.process(body_maker(env, factory, event_log, scenario_name))
    env.process(propeller_maker(env, factory, event_log, scenario_name))
    env.process(painter(env, factory, event_log, times, scenario_name))
    env.process(assembler(env, factory, event_log, times, scenario_name))
    env.run(until=1e6)

    event_log_df = pd.DataFrame(event_log)

    # Amostra ordenada
    sample_df = event_log_df[event_log_df['Product_id'] == 1].copy()
    ordem_eventos = [
        'Start Body Making', 'End Body Making',
        'Start Propeller Making', 'End Propeller Making',
        'Start Painting', 'End Painting',
        'Start Assembling', 'End Assembling'
    ]
    sample_df['ordem'] = sample_df['Machine_id'].apply(lambda x: ordem_eventos.index(x) if x in ordem_eventos else 999)
    sample_df = sample_df.sort_values(by='ordem').head(8).drop(columns=['ordem'])

    # Guarda para etapas finais
    resultados_eventos.append(event_log_df)
    resultados_amostras.append(sample_df)

    # Mostra resultados do cenário
    print("\n📄 Amostra ordenada:")
    display(sample_df)

    html_table = event_log_df.to_html(index=False)
    display(HTML(f"<div style='max-height: 300px; overflow-y: auto; border: 1px solid #ddd;'>{html_table}</div>"))

    plt.figure(figsize=(8, 4))
    sns.countplot(data=event_log_df, x='Resource', order=event_log_df['Resource'].value_counts().index)
    plt.title(f"Número de eventos por recurso - {scenario_name}")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

# -------------------------------
# 6. Display geral e gráfico geral
# -------------------------------
df_consolidado = pd.concat(resultados_eventos, ignore_index=True)
print("\n📄 Tabela geral consolidada:")
display(df_consolidado)

plt.figure(figsize=(8, 4))
sns.countplot(
    data=df_consolidado,
    x='Resource',
    hue='Cenario',
    order=df_consolidado['Resource'].value_counts().index
)
plt.title("Comparação geral de eventos por recurso entre cenários")
plt.xlabel("Recurso")
plt.ylabel("Número de eventos")
plt.xticks(rotation=45)
plt.legend(title="Cenário")
plt.tight_layout()
plt.show()

# -------------------------------
# 7. Salvar tabela e gráfico para o artigo
# -------------------------------
cenario_artigo = 1  # escolha aqui qual cenário usar no artigo (1 a 5)

# Salvar tabela do artigo
tabela_artigo = resultados_amostras[cenario_artigo - 1]
tabela_artigo.to_csv("tabela_artigo.csv", index=False)
print(f"\n📄 Tabela do artigo salva como 'tabela_artigo.csv' (Cenário {cenario_artigo})")

# Salvar gráfico do artigo
plt.figure(figsize=(6, 4))
sns.countplot(
    data=resultados_eventos[cenario_artigo - 1],
    x='Resource',
    order=resultados_eventos[cenario_artigo - 1]['Resource'].value_counts().index
)
plt.title(f"Número de eventos por recurso - Cenário {cenario_artigo}")
plt.xlabel("Recurso")
plt.ylabel("Número de eventos")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig("grafico_artigo.png", dpi=300)
plt.show()
print(f"📊 Gráfico do artigo salvo como 'grafico_artigo.png'")

from google.colab import files

# Baixar tabela do artigo
files.download("tabela_artigo.csv")

# Baixar gráfico do artigo
files.download("grafico_artigo.png")



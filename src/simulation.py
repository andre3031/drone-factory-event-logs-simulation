import simpy
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from IPython.display import display, HTML

# Cenários com tempos específicos
scenario_parameters = {
    "Scenario 1": {"setup": 2.0, "painting": 1.5, "assembly": 1.1},
    "Scenario 2": {"setup": 1.0, "painting": 1.5, "assembly": 1.1},
    "Scenario 3": {"setup": 2.0, "painting": 1.3, "assembly": 1.1},
    "Scenario 4": {"setup": 2.0, "painting": 1.5, "assembly": 1.0},
    "Scenario 5": {"setup": 1.0, "painting": 1.3, "assembly": 1.0}
}

# Executar para cada cenário
for scenario_name, times in scenario_parameters.items():
    print(f"\n🔹 {scenario_name} 🔹")

    event_log = []

    def log_event(product_id, event, time_ini, time_end, resource):
        event_log.append({
            'Product_id': product_id,
            'Machine_id': event,
            'Time_stamp_Ini': time_ini,
            'Time_stamp_Fim': time_end,
            'Simulated_time': time_end,
            'Resource': resource,
            'Cenario': scenario_name
        })

    class DroneFactory:
        def __init__(self, env):
            self.plastic = simpy.Container(env, capacity=1000, init=500)
            self.electronic = simpy.Container(env, capacity=100, init=100)
            self.first_body_buffer = simpy.Container(env, capacity=100, init=0)
            self.first_propeller_buffer = simpy.Container(env, capacity=100, init=0)
            self.second_body_buffer = simpy.Container(env, capacity=200, init=0)
            self.second_propeller_buffer = simpy.Container(env, capacity=200, init=0)
            self.dispatch = simpy.Container(env, capacity=500, init=0)

    def body_maker(env, factory):
        product_id = 1
        while True:
            start = env.now
            log_event(product_id, 'Start Body Making', start, None, 'body_maker')
            yield factory.plastic.get(1)
            yield env.timeout(1)
            yield factory.first_body_buffer.put(1)
            end = env.now
            log_event(product_id, 'End Body Making', start, end, 'body_maker')
            product_id += 1

    def propeller_maker(env, factory):
        product_id = 1
        while True:
            start = env.now
            log_event(product_id, 'Start Propeller Making', start, None, 'propeller_maker')
            yield factory.plastic.get(1)
            yield env.timeout(1)
            yield factory.first_propeller_buffer.put(4)
            end = env.now
            log_event(product_id, 'End Propeller Making', start, end, 'propeller_maker')
            product_id += 1

    def painter(env, factory):
        product_id = 1
        while True:
            start = env.now
            log_event(product_id, 'Start Painting', start, None, 'painter')
            yield factory.first_body_buffer.get(2)
            yield factory.first_propeller_buffer.get(8)
            yield env.timeout(times["painting"])
            yield factory.second_propeller_buffer.put(8)
            yield factory.second_body_buffer.put(2)
            end = env.now
            log_event(product_id, 'End Painting', start, end, 'painter')
            product_id += 1

    def assembler(env, factory):
        product_id = 1
        while True:
            start = env.now
            log_event(product_id, 'Start Assembling', start, None, 'assembler')
            yield factory.second_propeller_buffer.get(4)
            yield factory.second_body_buffer.get(1)
            yield factory.electronic.get(1)
            yield env.timeout(times["assembly"])
            yield factory.dispatch.put(1)
            end = env.now
            log_event(product_id, 'End Assembling', start, end, 'assembler')
            product_id += 1

    # Executar simulação
    env = simpy.Environment()
    factory = DroneFactory(env)
    env.process(body_maker(env, factory))
    env.process(propeller_maker(env, factory))
    env.process(painter(env, factory))
    env.process(assembler(env, factory))
    env.run(until=1e6)  # Tempo simbólico para teste

    # Tabela e gráfico
    event_log_df = pd.DataFrame(event_log)

    html_table = event_log_df.to_html(index=False)
    scrollable_html = f"""
    <div style="max-height: 400px; overflow-y: auto; border: 1px solid #ddd; padding: 5px;">
        {html_table}
    </div>
    """
    display(HTML(scrollable_html))

    plt.figure(figsize=(8, 4))
    sns.countplot(data=event_log_df, x='Resource', order=event_log_df['Resource'].value_counts().index)
    plt.title(f"Number of events per resource - {scenario_name}")
    plt.xlabel("Resource")
    plt.ylabel("Number of events")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

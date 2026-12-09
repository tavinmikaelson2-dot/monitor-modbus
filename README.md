# Monitor Modbus TCP em Python puro

Lê registradores de um **CLP ou dispositivo industrial via Modbus TCP** em intervalos regulares e grava tudo num CSV com data e hora, pronto pra abrir no Excel ou gerar gráfico.

O protocolo foi implementado **direto com sockets**, sem bibliotecas externas, montando o cabeçalho MBAP e o PDU na mão. Assim fica claro como o Modbus funciona por baixo.

Inclui um **simulador de CLP** (um tanque com nível, temperatura, vazão e bomba), pra testar sem hardware.

## Recursos

- Funções 03 (Read Holding Registers) e 04 (Read Input Registers)
- Endereço inicial, quantidade, unit id e intervalo configuráveis
- Trata as exceções Modbus (endereço ilegal, função ilegal etc.) com mensagem clara
- Se o CLP cair, registra a falha e continua tentando, sem derrubar o monitor
- CSV com `;`, que abre direto no Excel em português

## Testando com o simulador

Terminal 1:
```bash
python simulador_clp.py --porta 5020
```

Terminal 2:
```bash
python modbus_monitor.py 127.0.0.1 --porta 5020 --registros 0 4 --intervalo 1 --leituras 10
```

Saída:
```
2026-12-08T21:28:15 reg_0=53 reg_1=251 reg_2=0 reg_3=0
2026-12-08T21:28:16 reg_0=55 reg_1=251 reg_2=0 reg_3=0
```

| Registrador | Significado (simulador) |
|---|---|
| 0 | Nível do tanque (%) |
| 1 | Temperatura (décimos de °C, 251 = 25,1 °C) |
| 2 | Vazão (L/min) |
| 3 | Bomba (1 = ligada) |

## Usando com um CLP real

```bash
python modbus_monitor.py 192.168.0.10 --registros 0 10 --intervalo 5 --csv producao.csv
```

> ⚠️ Use só em equipamentos que você tem autorização pra acessar. O monitor apenas **lê**, nunca escreve no CLP.

## Tecnologias

Python 3.10+ (só biblioteca padrão: socket, struct, csv, socketserver)

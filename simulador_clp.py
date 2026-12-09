"""
Simulador simples de CLP Modbus TCP, pra testar o monitor sem hardware.

Simula um tanque: nível (%), temperatura (décimos de °C), vazão e estado da bomba
nos holding registers 0 a 3. Responde às funções 03 e 04.

Uso:
    python simulador_clp.py --porta 5020
"""
import argparse
import math
import socketserver
import struct
import time

INICIO = time.time()


def registradores() -> list[int]:
    t = time.time() - INICIO
    nivel = int(50 + 40 * math.sin(t / 10))           # 10 a 90 %
    temperatura = int(250 + 30 * math.sin(t / 25))    # 22,0 a 28,0 °C
    bomba = 1 if nivel < 50 else 0
    vazao = 120 if bomba else 0                       # L/min
    return [nivel, temperatura, vazao, bomba] + [0] * 96


class TratadorModbus(socketserver.BaseRequestHandler):
    def handle(self):
        while True:
            cab = self.request.recv(7)
            if len(cab) < 7:
                return
            trans, proto, tamanho, unidade = struct.unpack(">HHHB", cab)
            pdu = self.request.recv(tamanho - 1)
            funcao = pdu[0]
            if funcao not in (3, 4):
                resp = struct.pack(">BB", funcao | 0x80, 1)
            else:
                inicio, qtd = struct.unpack(">HH", pdu[1:5])
                regs = registradores()
                if inicio + qtd > len(regs) or not 1 <= qtd <= 125:
                    resp = struct.pack(">BB", funcao | 0x80, 2)
                else:
                    valores = regs[inicio:inicio + qtd]
                    resp = struct.pack(f">BB{qtd}H", funcao, qtd * 2, *valores)
            self.request.sendall(struct.pack(">HHHB", trans, 0, len(resp) + 1, unidade) + resp)


class Servidor(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Simulador de CLP Modbus TCP")
    p.add_argument("--porta", type=int, default=5020)
    args = p.parse_args()
    with Servidor(("0.0.0.0", args.porta), TratadorModbus) as srv:
        print(f"Simulador Modbus TCP ouvindo na porta {args.porta} (Ctrl+C pra parar)")
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass

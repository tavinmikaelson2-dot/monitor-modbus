"""
Monitor Modbus TCP: lê registradores de um CLP em intervalos e grava em CSV.

Implementa o protocolo Modbus TCP direto com sockets, sem bibliotecas externas,
pra deixar claro como o pacote é montado (MBAP header + PDU).

Uso:
    python modbus_monitor.py 192.168.0.10 --registros 0 4 --intervalo 1 --csv leituras.csv
    python modbus_monitor.py 127.0.0.1 --porta 5020 --leituras 5      # com o simulador

Funções suportadas: 03 (Read Holding Registers) e 04 (Read Input Registers).
"""
import argparse
import csv
import socket
import struct
import sys
import time
from datetime import datetime
from pathlib import Path

EXCECOES = {
    1: "função ilegal",
    2: "endereço de dado ilegal",
    3: "valor de dado ilegal",
    4: "falha no dispositivo escravo",
    6: "dispositivo ocupado",
}


class ErroModbus(Exception):
    pass


class ClienteModbusTCP:
    def __init__(self, host: str, porta: int = 502, unidade: int = 1, timeout: float = 3.0):
        self.host, self.porta, self.unidade, self.timeout = host, porta, unidade, timeout
        self.sock: socket.socket | None = None
        self.transacao = 0

    def conectar(self) -> None:
        self.sock = socket.create_connection((self.host, self.porta), timeout=self.timeout)

    def fechar(self) -> None:
        if self.sock:
            self.sock.close()
            self.sock = None

    def __enter__(self):
        self.conectar()
        return self

    def __exit__(self, *_):
        self.fechar()

    def _receber(self, n: int) -> bytes:
        dados = b""
        while len(dados) < n:
            parte = self.sock.recv(n - len(dados))
            if not parte:
                raise ErroModbus("conexão fechada pelo dispositivo")
            dados += parte
        return dados

    def ler_registradores(self, inicio: int, quantidade: int, funcao: int = 3) -> list[int]:
        if not 1 <= quantidade <= 125:
            raise ValueError("quantidade deve estar entre 1 e 125")
        self.transacao = (self.transacao + 1) % 0x10000
        pdu = struct.pack(">BHH", funcao, inicio, quantidade)
        # MBAP: id da transação, protocolo (0), tamanho (unidade + PDU), unidade
        mbap = struct.pack(">HHHB", self.transacao, 0, len(pdu) + 1, self.unidade)
        self.sock.sendall(mbap + pdu)

        trans, _proto, tamanho, _unid = struct.unpack(">HHHB", self._receber(7))
        resposta = self._receber(tamanho - 1)
        if trans != self.transacao:
            raise ErroModbus("resposta com id de transação diferente")
        if resposta[0] & 0x80:
            codigo = resposta[1]
            raise ErroModbus(f"exceção {codigo}: {EXCECOES.get(codigo, 'desconhecida')}")
        n_bytes = resposta[1]
        return list(struct.unpack(f">{n_bytes // 2}H", resposta[2:2 + n_bytes]))


def monitorar(args) -> int:
    caminho = Path(args.csv)
    novo = not caminho.exists()
    inicio, qtd = args.registros
    cabecalho = ["data_hora"] + [f"reg_{inicio + i}" for i in range(qtd)]
    feitas = 0
    with caminho.open("a", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f, delimiter=";")
        if novo:
            escritor.writerow(cabecalho)
        while args.leituras == 0 or feitas < args.leituras:
            agora = datetime.now().isoformat(timespec="seconds")
            try:
                with ClienteModbusTCP(args.host, args.porta, args.unidade) as cli:
                    valores = cli.ler_registradores(inicio, qtd, args.funcao)
                escritor.writerow([agora] + valores)
                f.flush()
                print(agora, " ".join(f"{c}={v}" for c, v in zip(cabecalho[1:], valores)))
            except (OSError, ErroModbus) as e:
                print(f"{agora} ! falha na leitura: {e}")  # segue tentando
            feitas += 1
            if args.leituras == 0 or feitas < args.leituras:
                time.sleep(args.intervalo)
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Lê registradores Modbus TCP e grava em CSV.")
    p.add_argument("host", help="IP do CLP / dispositivo")
    p.add_argument("--porta", type=int, default=502)
    p.add_argument("--unidade", type=int, default=1, help="unit id / endereço escravo")
    p.add_argument("--registros", type=int, nargs=2, default=[0, 4], metavar=("INICIO", "QTD"))
    p.add_argument("--funcao", type=int, choices=[3, 4], default=3,
                   help="3 = holding registers, 4 = input registers")
    p.add_argument("--intervalo", type=float, default=1.0, help="segundos entre leituras")
    p.add_argument("--leituras", type=int, default=0, help="0 = infinito (Ctrl+C pra parar)")
    p.add_argument("--csv", default="leituras.csv")
    args = p.parse_args(argv)
    try:
        return monitorar(args)
    except KeyboardInterrupt:
        print("\nencerrado")
        return 0


if __name__ == "__main__":
    sys.exit(main())

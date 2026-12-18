"""Agente didático offline. Execute com python agenda.py."""
from collections import Counter
from config import PRIMEIRA_HORA, ULTIMA_HORA, FRASES_AGENDAR, FRASES_CONSULTAR
if not 0 <= PRIMEIRA_HORA <= 15 < 17 <= ULTIMA_HORA <= 23:
    raise ValueError("Mantenha os eventos das 15h e das 17h dentro do intervalo de 0h a 23h.")
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from math import log
import json, re, secrets, sqlite3, unicodedata, webbrowser

PASTA = Path(__file__).resolve().parent
EXEMPLOS = {
    "consultar": FRASES_CONSULTAR + ["tenho alguma reunião", "qual o compromisso",
                  "posso consultar a agenda", "o que tenho marcado",
                  "qual o horário", "ver agenda", "tem vaga", "consultar horário"],
    "agendar": FRASES_AGENDAR + ["agendar uma reunião", "reserve um horário",
                "marque reunião", "criar compromisso",
                "reservar uma reunião", "agende reunião", "marcar reunião", "marque um encontro"]
}

def palavras(texto):
    simples = unicodedata.normalize("NFKD", texto.lower()).encode("ascii", "ignore").decode()
    return re.findall("[a-z]+", simples)

# Naive Bayes multinomial com suavização de Laplace e classes equiprováveis.
contagens = {k: Counter(p for frase in frases for p in palavras(frase))
             for k, frases in EXEMPLOS.items()}
vocabulario = set().union(*contagens.values())

def intencao(texto):
    tokens = [p for p in palavras(texto) if p in vocabulario]
    if not tokens or set(palavras(texto)) & {"nao","cancelar","cancele","desmarcar","remarcar"}:
        return None
    def pontuar(c):
        total = sum(c.values()) + len(vocabulario)
        return sum(log((c[t] + 1) / total) for t in tokens)
    notas = {k: pontuar(c) for k,c in contagens.items()}
    if abs(notas["agendar"] - notas["consultar"]) < 0.55:
        return None
    return max(notas, key=notas.get)

def horario(texto):
    numeros = re.findall(r"\d+", texto)
    if len(numeros) != 1 or len(numeros[0]) > 2 or not PRIMEIRA_HORA <= int(numeros[0]) <= ULTIMA_HORA:
        return None
    return int(numeros[0])

def sugerir(agenda, hora):
    return next((h for h in range(hora, ULTIMA_HORA + 1) if h not in agenda), None)

class Agenda:
    def __init__(self, arquivo):
        self.dia = (date.today() + timedelta(days=1)).isoformat()
        self.db = sqlite3.connect(arquivo)
        self.pendentes = {}
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS eventos(dia TEXT, hora INTEGER, nome TEXT, PRIMARY KEY(dia,hora))")
            for h,n in [(15,"Consulta"),(17,"Treino")]:
                self.db.execute("INSERT OR IGNORE INTO eventos VALUES (?,?,?)",(self.dia,h,n))

    def listar(self):
        return dict(self.db.execute("SELECT hora,nome FROM eventos WHERE dia=?",(self.dia,)))

    def pedir(self, texto):
        tarefa, hora = intencao(texto), horario(texto)
        if not tarefa or not hora:
            return dict(msg=f"Tente consultar ou marcar uma reunião entre {PRIMEIRA_HORA}h e {ULTIMA_HORA}h, em hora cheia.")
        agenda = self.listar()
        if tarefa == "consultar":
            return dict(tipo=tarefa, msg=f'{hora}h · {agenda.get(hora, "Livre")}')
        vaga = sugerir(agenda, hora)
        if not vaga:
            return dict(tipo=tarefa, msg="Sem vagas a partir desse horário.")
        chave = secrets.token_urlsafe(18)
        self.pendentes[chave] = vaga
        motivo = f"{hora}h · {agenda[hora]}. " if vaga != hora else ""
        return dict(tipo=tarefa, msg=motivo+f"Pode ser às {vaga}h?", chave=chave, hora=vaga)

    def confirmar(self, chave):
        hora = self.pendentes.pop(chave, None)
        if hora is None:
            return dict(msg="Proposta encerrada. Faça outro pedido.")
        # O banco verifica a vaga durante a gravação, inclusive se outra aba a ocupou.
        try:
            with self.db:
                self.db.execute("INSERT INTO eventos VALUES (?,?,?)",(self.dia,hora,"Reunião"))
        except sqlite3.IntegrityError:
            return dict(msg="Horário ocupado. Consulte novamente.")
        return dict(tipo="confirmado",msg=f"Reunião salva às {hora}h.")

    def exportar(self, h):
        if self.listar().get(h) != "Reunião":
            return None
        inicio = datetime.fromisoformat(self.dia).replace(hour=h)
        fim = inicio + timedelta(hours=1)
        linhas = ["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//BUBA//Agenda//PT-BR","BEGIN:VEVENT",
                  f"UID:buba-{self.dia}-{h}@agenda.local",
                  f"DTSTAMP:{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}",
                  f"DTSTART:{inicio:%Y%m%dT%H%M%S}",f"DTEND:{fim:%Y%m%dT%H%M%S}",
                  "SUMMARY:Reunião","END:VEVENT","END:VCALENDAR",""]
        return "\r\n".join(linhas).encode()

class Web(BaseHTTPRequestHandler):
    def responder(self, dados, tipo="application/json", arquivo=False):
        if isinstance(dados,dict):
            dados = json.dumps(dados,ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type",tipo+"; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Frame-Options","DENY")
        if arquivo:
            self.send_header("Content-Disposition",'attachment; filename="reuniao.ics"')
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self):
        if self.headers.get("Host") != host:
            return self.send_error(403)
        if self.path == "/":
            return self.responder((PASTA/"index.html").read_bytes(),"text/html")
        if self.path == "/agenda":
            return self.responder(dict(eventos=app.listar(),dia=app.dia,inicio=PRIMEIRA_HORA,fim=ULTIMA_HORA))
        if re.fullmatch("/evento/[0-9]{1,2}",self.path):
            dados = app.exportar(int(self.path.split("/")[-1]))
            if dados:
                return self.responder(dados,"text/calendar",True)
        self.send_error(404)

    def do_POST(self):
        if self.headers.get("Origin") != "http://"+host or self.headers.get("Host") != host:
            return self.send_error(403)
        try:
            n = int(self.headers.get("Content-Length",0))
            if not 0 < n <= 2000: raise ValueError
            obj = json.loads(self.rfile.read(n))
            if self.path == "/pedir":
                r = app.pedir(str(obj["texto"]))
            elif self.path == "/confirmar":
                r = app.confirmar(str(obj["chave"]))
            elif self.path == "/cancelar":
                app.pendentes.pop(str(obj["chave"]),None)
                r = dict(msg="Proposta descartada.")
            else: return self.send_error(404)
            self.responder(r)
        except (KeyError,ValueError,TypeError):
            self.send_error(400)

if __name__ == "__main__":
    app = Agenda(PASTA/"agenda.sqlite")
    with HTTPServer(("127.0.0.1",0),Web) as server:
        host = "127.0.0.1:"+str(server.server_port)
        print("http://"+host,flush=True)
        webbrowser.open("http://"+host)
        try: server.serve_forever()
        except KeyboardInterrupt: pass

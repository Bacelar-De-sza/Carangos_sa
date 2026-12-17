# Autor(es): Célio Henrique Bacelar de Souza | Turma: DS 105039 | Data: 16/12/2026
"""Interface web local da Carangos S/A (HTML, CSS e JavaScript embutidos).

Inicie pelo main.py --gui. Usa apenas a biblioteca padrão de Python e
as funções dos módulos existentes. Os dados de sessão ficam em memória.
"""
import contextlib
import importlib
import io
import json
import math
import queue
import secrets
import threading
import webbrowser
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

import config as cfg

SETORES = ("operacional", "estoque", "financeiro", "rh")
PASTA_RELATORIOS = Path(__file__).resolve().parent / "relatorios"


class SessaoCancelada(BaseException):
    """Interrompe um menu sem tratar o cancelamento como entrada inválida."""


class Saida(io.TextIOBase):
    """Encaminha os prints do módulo para o painel de interação."""
    def __init__(self, eventos):
        self.eventos = eventos

    def write(self, texto):
        if texto:
            self.eventos.put({"tipo": "texto", "texto": texto})
        return len(texto)

    def flush(self):
        return None


class Sistema:
    """Mantém uma única sessão e encaminha chamadas aos módulos reais."""
    def __init__(self):
        self.dados = {setor: {} for setor in SETORES}
        self.lock = threading.RLock()
        self.eventos = queue.Queue()
        self.respostas = queue.Queue()
        self.ativo = None
        self.esperando = False
        self.token = secrets.token_urlsafe(24)

    def modulo(self, setor):
        if setor not in SETORES:
            raise ValueError("Setor inválido.")
        return importlib.import_module(setor)

    def livre(self):
        if self.ativo is not None:
            raise ValueError("Finalize ou encerre o menu em andamento primeiro.")

    def estado(self):
        """Expõe indicadores confirmados, sem inventar dados ou divulgar cadastros."""
        with self.lock:
            op = self.dados["operacional"]
            est = self.dados["estoque"]
            fin = self.dados["financeiro"]
            rh = self.dados["rh"]
            def numero(valor):
                return valor if isinstance(valor, (int, float)) and not isinstance(valor, bool) and math.isfinite(valor) else None
            geral = op.get("indicadores", {}).get("geral", {})
            turnos = []
            for turno in cfg.TURNOS:
                ind = op.get("indicadores", {}).get(turno, {})
                turnos.append({"nome": turno, "real": numero(ind.get("projecao_mensal")),
                               "ideal": cfg.CAPACIDADE_MENSAL_POR_TURNO[turno]})
            return {
                "ativo": self.ativo,
                "esperando": self.esperando,
                "setores": {s: bool(self.dados[s]) for s in SETORES},
                "mensal": numero(op.get("producao_mensal_real")),
                "diaria": numero(op.get("producao_diaria_media")),
                "eficiencia": numero(geral.get("eficiencia")),
                "classificacao": geral.get("classificacao"),
                "insumos": numero(est.get("custo_insumos_veiculo")),
                "lucro": numero(fin.get("lucro_mensal")),
                "funcionarios": len(rh["funcionarios"]) if isinstance(rh.get("funcionarios"), list) else None,
                "turnos": turnos,
                "producao": op.get("producao", {}),
                "capacidade": cfg.CAPACIDADE_TOTAL_MENSAL,
                "dias": list(cfg.DIAS_OPERACAO),
                "nomes_turnos": list(cfg.TURNOS),
                "limites": {t: cfg.CAPACIDADE_MENSAL_POR_TURNO[t] / cfg.DIAS_MES for t in cfg.TURNOS},
            }

    def calcular_producao(self, producao, confirmado):
        """Valida a entrada gráfica e reutiliza o cálculo original do Operacional."""
        with self.lock:
            self.livre()
            if not isinstance(producao, dict) or set(producao) != set(cfg.TURNOS):
                raise ValueError("Informe a produção dos três turnos.")
            excedentes = []
            for turno in cfg.TURNOS:
                valores = producao[turno]
                if not isinstance(valores, list) or len(valores) != len(cfg.DIAS_OPERACAO):
                    raise ValueError("Informe a produção de todos os dias.")
                for dia, valor in zip(cfg.DIAS_OPERACAO, valores):
                    if type(valor) is not int or valor < 0:
                        raise ValueError("Cada lançamento deve ser um inteiro maior ou igual a zero.")
                    if valor > cfg.CAPACIDADE_MENSAL_POR_TURNO[turno] / cfg.DIAS_MES:
                        excedentes.append(f"{turno} / {dia}: {valor}")
            if excedentes and confirmado is not True:
                return {"confirmar": excedentes}
            modulo = self.modulo("operacional")
            calcular = getattr(modulo, "calcular_resultados", None)
            if not callable(calcular):
                raise ValueError("Atualize o operacional.py antes de usar o formulário visual.")
            resultado = calcular(producao)
            if not isinstance(resultado, dict):
                raise ValueError("O Operacional não retornou o dicionário esperado.")
            self.dados["operacional"] = resultado
            return {"ok": True}

    def entrada(self, mensagem=""):
        """Substitui temporariamente o input do terminal por uma pergunta na tela."""
        with self.lock:
            self.esperando = True
            self.eventos.put({"tipo": "pergunta", "texto": str(mensagem)})
        resposta = self.respostas.get()
        with self.lock:
            self.esperando = False
        if resposta is None:
            raise SessaoCancelada()
        self.eventos.put({"tipo": "resposta", "texto": str(resposta) + "\n"})
        return resposta

    def iniciar(self, setor):
        """Executa a função de entrada já definida no contrato dos setores."""
        with self.lock:
            self.livre()
            modulo = self.modulo(setor)
            executar = getattr(modulo, "executar", None)
            if not callable(executar):
                raise ValueError("O setor não possui executar(dados_sistema).")
            self.eventos = queue.Queue()
            self.respostas = queue.Queue()
            self.ativo = setor
            self.esperando = False
            dados = deepcopy(self.dados)
            threading.Thread(target=self.rodar, args=(setor, executar, dados), daemon=True).start()

    def rodar(self, setor, executar, dados):
        """Adapta input/print dos menus em uma única execução, sem mudar os setores."""
        try:
            with patch("builtins.input", self.entrada), contextlib.redirect_stdout(Saida(self.eventos)):
                resultado = executar(dados)
            if resultado is not None:
                if not isinstance(resultado, dict):
                    raise ValueError("O retorno de executar deve ser um dicionário ou None.")
                with self.lock:
                    self.dados[setor] = resultado
            self.eventos.put({"tipo": "fim", "texto": "Menu encerrado. Dados retornados ao painel." if resultado is not None else "Menu encerrado sem novos dados."})
        except SessaoCancelada:
            self.eventos.put({"tipo": "fim", "texto": "Menu interrompido. Os resultados não retornados foram descartados."})
        except (KeyboardInterrupt, EOFError):
            self.eventos.put({"tipo": "fim", "texto": "Entrada interrompida."})
        except Exception as erro:
            self.eventos.put({"tipo": "erro", "texto": f"{type(erro).__name__}: {erro}"})
        finally:
            with self.lock:
                self.ativo = None
                self.esperando = False

    def responder(self, resposta):
        with self.lock:
            if not self.ativo or not self.esperando:
                raise ValueError("Não existe uma pergunta aguardando resposta.")
            if not isinstance(resposta, str) or len(resposta) > 4000:
                raise ValueError("Resposta inválida.")
            self.esperando = False
            self.respostas.put(resposta)

    def cancelar(self):
        with self.lock:
            if not self.esperando:
                raise ValueError("Não há uma entrada em espera para interromper.")
            self.esperando = False
            self.respostas.put(None)

    def ler_eventos(self):
        eventos = []
        with self.lock:
            while len(eventos) < 1000:
                try:
                    eventos.append(self.eventos.get_nowait())
                except queue.Empty:
                    break
            return {"eventos": eventos, "ativo": self.ativo, "esperando": self.esperando}

    def relatorio(self, setor, formato):
        """Chama o relatório de cada setor; somente o modelo original grava arquivos."""
        with self.lock:
            self.livre()
            modulo = self.modulo(setor)
            if formato not in ("txt", "json"):
                raise ValueError("Escolha TXT ou JSON.")
            dados = self.dados[setor]
            if not dados:
                raise ValueError("Execute e finalize o setor antes de gerar seu relatório.")
            gerar = getattr(modulo, "gerar_relatorio_" + setor, None)
            if not callable(gerar):
                raise ValueError("A função de relatório ainda não está disponível no setor.")
            saida = io.StringIO()
            with contextlib.redirect_stdout(saida):
                caminho = gerar(dados, formato)
            if not caminho:
                raise ValueError(saida.getvalue().strip() or "O setor não retornou o caminho do relatório. Use a opção de relatório dentro do menu do setor.")
            return {"arquivo": Path(caminho).name, "mensagem": saida.getvalue()}

    def arquivos(self):
        """Lista apenas relatórios existentes, sem criar arquivos adicionais."""
        if not PASTA_RELATORIOS.exists():
            return []
        return [{"nome": p.name, "bytes": p.stat().st_size} for p in sorted(PASTA_RELATORIOS.iterdir(), key=lambda p: p.name, reverse=True)
                if p.is_file() and not p.is_symlink() and p.suffix.lower() in (".txt", ".json")]


HTML = r'''<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Carangos S/A | Gestão industrial</title>
<style>
:root{--nav:#102539;--nav2:#18374e;--blue:#1462c6;--ink:#152b40;--muted:#63768a;--bg:#eff3f7;--line:#dce5ee;--green:#087e67;--white:#fff;--amber:#a15c0c}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px 'Segoe UI',Arial,sans-serif}button,input,select{font:inherit}button{cursor:pointer}button:disabled{opacity:.5;cursor:not-allowed}button:focus-visible,input:focus-visible,select:focus-visible{outline:3px solid #75b9ff;outline-offset:2px}.shell{display:grid;grid-template-columns:244px minmax(0,1fr);min-height:100vh}.side{position:sticky;top:0;height:100vh;display:flex;flex-direction:column;background:var(--nav);color:#fff;padding:26px 17px}.brand{display:flex;align-items:center;gap:12px;padding:4px 9px 32px}.mark{width:43px;height:43px;border-radius:11px;background:#216bce;display:grid;place-items:center;font-size:24px;font-weight:900;letter-spacing:-2px}.brand b{display:block;font-size:18px;letter-spacing:.4px}.brand small{color:#9bb0c4;font-size:11px}.nav-label{font-size:10px;font-weight:700;letter-spacing:1.8px;color:#8da6bc;margin:7px 12px 10px}.nav{display:flex;flex-direction:column;gap:5px}.nav button{border:0;background:transparent;color:#bfcedc;text-align:left;padding:12px 12px;border-radius:8px;display:flex;gap:12px;align-items:center;font-weight:600}.nav button:hover{background:#1d4059;color:#fff}.nav button.sel{background:#2166b9;color:white}.icon{display:inline-grid;place-items:center;width:24px;height:24px;font-size:17px;flex:none}.foot{margin-top:auto;padding:16px 10px;border-top:1px solid #345066;color:#a8bbca;font-size:11px;line-height:1.7}.foot b{color:white}.top{height:72px;background:#fff;border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between;padding:0 32px;gap:15px}.crumb{color:var(--muted);font-size:13px}.crumb b{color:var(--ink)}.local{display:inline-flex;gap:7px;align-items:center;color:var(--green);background:#e7f6f1;padding:7px 11px;border-radius:20px;font-size:11px;font-weight:700}.dot{width:7px;height:7px;background:currentColor;border-radius:50%;display:inline-block}.main{max-width:1440px;margin:auto;padding:28px 32px 48px}.heading{display:flex;justify-content:space-between;align-items:flex-end;gap:15px;margin-bottom:22px}.eyebrow{font-size:11px;color:var(--blue);letter-spacing:1.6px;font-weight:750;text-transform:uppercase}h1{font-size:30px;margin:6px 0 6px;letter-spacing:-.9px}h2{font-size:18px;margin:0 0 5px}h3{font-size:14px;margin:0 0 10px}p{line-height:1.55;margin:5px 0;color:var(--muted)}.panel,.card{background:#fff;border:1px solid var(--line);border-radius:12px;box-shadow:0 2px 7px #10253907}.hero{background:linear-gradient(110deg,#153550,#1d5179);color:#fff;border-radius:14px;padding:23px 26px;margin-bottom:22px;display:flex;align-items:center;justify-content:space-between;gap:20px}.hero p{color:#c9dbeb;max-width:600px}.hero strong{font-size:28px;white-space:nowrap}.hero .eyebrow{color:#91c7ff}.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin-bottom:20px}.card{padding:18px}.card .caption{font-size:12px;font-weight:650;color:var(--muted)}.card .value{font-size:27px;font-weight:750;letter-spacing:-.6px;margin:13px 0 5px;overflow-wrap:anywhere}.card small{font-size:11px;color:var(--muted)}.tag{display:inline-block;border-radius:6px;background:#e9f1fd;color:#205da1;font-size:10px;padding:5px 8px;font-weight:750;white-space:nowrap}.tag.ok{background:#e4f4ee;color:var(--green)}.split{display:grid;grid-template-columns:1.35fr 1fr;gap:18px;margin-bottom:20px}.panel{padding:22px;margin-bottom:18px}.split .panel{margin-bottom:0}.panel-head{display:flex;align-items:flex-start;justify-content:space-between;gap:10px;margin-bottom:19px}.btn{background:var(--blue);color:#fff;border:1px solid var(--blue);border-radius:7px;padding:10px 15px;font-weight:650;white-space:nowrap}.btn.alt{background:white;color:var(--ink);border:1px solid #cbd8e5}.btn.danger{background:#fff;color:#9b3434;border-color:#e4c3c3}.btn.small{padding:7px 11px;font-size:12px}.actions{display:flex;align-items:center;flex-wrap:wrap;gap:9px}.row{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:13px 0;border-bottom:1px solid #eaf0f5}.row:last-child{border-bottom:0}.row b{font-size:13px}.row small{display:block;color:var(--muted);margin-top:3px}.bar-row{margin:18px 0}.bar-head{display:flex;justify-content:space-between;gap:8px;font-size:12px;margin-bottom:6px}.track{height:9px;background:#e6edf5;border-radius:10px;overflow:hidden}.fill{height:100%;background:#216bce;border-radius:10px}.bar-row small{color:var(--muted);display:block;margin-top:5px}.note{padding:12px 15px;background:#edf5ff;border:1px solid #d4e5fa;border-radius:8px;color:#285a89;font-size:12px;line-height:1.6;margin:12px 0}.table-scroll{overflow:auto}table{border-collapse:collapse;width:100%;min-width:560px}th,td{text-align:left;padding:12px 10px;border-bottom:1px solid #e7edf3}th{font-size:11px;text-transform:uppercase;letter-spacing:.5px;color:var(--muted);background:#f6f8fb}td{font-size:13px}td input{width:74px;border:1px solid #cedae7;border-radius:6px;padding:9px 7px;background:#fff;color:var(--ink)}.field{border:1px solid #bdccda;border-radius:7px;padding:11px 12px;min-width:0;background:#fff;color:var(--ink)}.terminal{height:330px;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;background:#142739;color:#d9e9f7;padding:18px;border-radius:8px;font:13px/1.55 Consolas,monospace;margin:12px 0}.prompt{font-weight:650;margin:10px 0;white-space:pre-wrap}.formrow{display:flex;gap:8px}.formrow input{flex:1}.empty{color:var(--muted);text-align:center;padding:25px}.hidden{display:none!important}#toast{position:fixed;bottom:24px;right:24px;max-width:460px;z-index:8;padding:14px 18px;border-radius:9px;background:#153550;color:white;box-shadow:0 6px 24px #0003;white-space:pre-wrap}.file{font:13px Consolas,monospace;color:var(--ink);overflow-wrap:anywhere}.filelink{color:var(--blue);text-decoration:none;font-weight:650}.hint{font-size:12px;color:var(--muted)}.section-label{font-size:12px;font-weight:700;letter-spacing:.5px;color:var(--muted);margin-bottom:12px}.kpirow{display:flex;gap:22px;flex-wrap:wrap}.kpirow b{display:block;font-size:20px;margin-top:6px}.kpirow span{font-size:11px;color:var(--muted)}.warning{color:var(--amber)}@media(max-width:1100px){.grid{grid-template-columns:repeat(2,1fr)}.split{grid-template-columns:1fr}.main{padding:24px}.top{padding:0 24px}}@media(max-width:720px){.shell{grid-template-columns:1fr}.side{position:static;height:auto;padding:12px}.brand{padding:4px 8px 12px}.nav{display:grid;grid-template-columns:repeat(2,1fr)}.nav-label,.foot{display:none}.top{height:54px;padding:0 15px}.main{padding:18px 14px}.hero{flex-direction:column;align-items:flex-start}.heading{align-items:flex-start;flex-direction:column}.grid{gap:9px}.card{padding:13px}.card .value{font-size:22px}h1{font-size:25px}.panel{padding:15px}}
</style></head><body><div class="shell"><aside class="side"><div class="brand"><div class="mark">C.</div><div><b>CARANGOS S/A</b><small>GESTÃO INDUSTRIAL</small></div></div><div class="nav-label">AMBIENTE DE GESTÃO</div><nav class="nav" id="nav"><button data-page="dashboard" class="sel"><span class="icon">▦</span>Visão geral</button><button data-page="operacional"><span class="icon">▥</span>Operacional</button><button data-page="estoque"><span class="icon">▤</span>Estoque</button><button data-page="financeiro"><span class="icon">$</span>Financeiro</button><button data-page="rh"><span class="icon">♙</span>Recursos Humanos</button><button data-page="relatorios"><span class="icon">▧</span>Relatórios</button></nav><div class="foot"><b>Carangos ERP · Acadêmico</b><br>Projeto de Lógica de Programação<br>Dados em memória nesta sessão.</div></aside><div><header class="top"><div class="crumb">Gestão industrial / <b id="crumb">Visão geral</b></div><span class="local"><i class="dot"></i> Sessão local</span></header><main class="main" id="main"></main></div></div><div id="toast" class="hidden" role="status"></div>
<script>
const TOKEN='__TOKEN__'; const $=id=>document.getElementById(id); const nomes={dashboard:'Visão geral',operacional:'Operacional',estoque:'Estoque',financeiro:'Financeiro',rh:'Recursos Humanos',relatorios:'Relatórios'};const descr={operacional:'Produção semanal, projeções e eficiência por turno.',estoque:'Cadastro, pesquisa, custos de consumo e reposição de insumos.',financeiro:'Despesas, preço de venda, resultados e ponto de equilíbrio.',rh:'Cadastro de funcionários e cálculo da folha de pagamento.'};const setores=['operacional','estoque','financeiro','rh'];let state={},page='dashboard',logs='',prompt='',busy=false,waiting=false,toastTimer, polling=false;const num=(v,d=2)=>typeof v==='number'?v.toLocaleString('pt-BR',{minimumFractionDigits:d,maximumFractionDigits:d}):'—';const money=v=>typeof v==='number'?v.toLocaleString('pt-BR',{style:'currency',currency:'BRL'}):'—';const pct=v=>typeof v==='number'?num(v)+'%':'—';const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));const tnome=s=>({manha:'Manhã',tarde:'Tarde',noite:'Noite'}[s]||s);
async function api(path,data){let opts=data===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-Carangos-Token':TOKEN},body:JSON.stringify(data)};let r=await fetch('/api/'+path,opts);let j=await r.json();if(!r.ok)throw Error(j.erro||'Falha na comunicação');return j}
function notify(m){$('toast').textContent=m;$('toast').classList.remove('hidden');clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').classList.add('hidden'),6500)}
async function refresh(){state=await api('estado');busy=!!state.ativo;waiting=state.esperando;}
function head(title,subtitle,eyebrow='GESTÃO INTEGRADA'){return `<div class="heading"><div><div class="eyebrow">${eyebrow}</div><h1>${title}</h1><p>${subtitle}</p></div></div>`}
function card(label,value,sub){return `<div class="card"><div class="caption">${label}</div><div class="value">${value}</div><small>${sub}</small></div>`}
function status(s){return state.setores?.[s]?'<span class="tag ok">Dados recebidos</span>':'<span class="tag">Sem resultados</span>'}
function bars(){return (state.turnos||[]).map(t=>`<div class="bar-row"><div class="bar-head"><b>${tnome(t.nome)}</b><span>${num(t.real)} / ${num(t.ideal,0)}</span></div><div class="track"><div class="fill" style="width:${t.real===null?0:Math.max(0,Math.min(100,t.real/t.ideal*100))}%"></div></div><small>${t.real===null?'Aguardando cadastro':pct(t.real/t.ideal*100)+' da capacidade ideal'}</small></div>`).join('')}
function dash(){return head('Visão geral','Acompanhe os resultados de todos os setores em um único painel.')+`<div class="hero"><div><div class="eyebrow">CARANGOS S/A · PLANTA INDUSTRIAL</div><h2 style="font-size:24px;margin-top:8px">Da linha de produção à gestão de pessoas.</h2><p>Os resultados abaixo vêm dos módulos Python. Nenhum indicador é preenchido com dados fictícios.</p></div><div><div class="eyebrow">CAPACIDADE MENSAL IDEAL</div><strong>${num(state.capacidade,0)} veículos</strong></div></div><div class="grid">${card('Produção projetada / mês',num(state.mensal),'Operacional · veículos')}${card('Eficiência produtiva',pct(state.eficiencia),esc(state.classificacao||'Aguardando produção'))}${card('Custo de insumos / veículo',money(state.insumos),'Estoque · custo unitário')}${card('Lucro mensal',money(state.lucro),'Financeiro · resultado')}</div><div class="split"><section class="panel"><div class="panel-head"><div><h2>Produção por turno</h2><p>Projeção real versus capacidade ideal</p></div><span class="tag">VEÍCULOS / MÊS</span></div>${bars()}</section><section class="panel"><div class="panel-head"><div><h2>Setores da fábrica</h2><p>Estado dos dados na sessão</p></div></div>${setores.map(s=>`<div class="row"><div><b>${nomes[s]}</b><small>${s==='rh'&&state.funcionarios!==null?num(state.funcionarios,0)+' funcionários':descr[s]}</small></div>${status(s)}<button class="btn alt small" onclick="go('${s}')">Abrir</button></div>`).join('')}</section></div><div class="note">Ordem recomendada: Operacional → Estoque → Financeiro. O RH pode ser executado independentemente. Recalcule os setores dependentes se os dados de origem mudarem.</div>`}
function consolePanel(s){return `<section class="panel" id="console"><div class="panel-head"><div><h2>Menu funcional do setor</h2><p>Utiliza a função executar(dados_sistema) e as validações já existentes no módulo.</p></div>${status(s)}</div><div class="actions"><button class="btn" id="start" onclick="start('${s}')">Iniciar menu</button><button class="btn danger" id="cancel" onclick="cancelMenu()" disabled>Interromper</button></div><div class="terminal" id="log" role="log"></div><div id="prompt" class="prompt"></div><form class="formrow" id="answer"><input class="field" id="response" autocomplete="off" placeholder="Digite a resposta do menu" disabled><button class="btn" id="send" disabled>Enviar</button></form><p class="hint">Use a opção de voltar do menu para retornar os resultados ao painel. Interromper descarta os resultados ainda não retornados.</p></section>`}
function opform(){let dias=state.dias||[],ts=state.nomes_turnos||[];return `<section class="panel"><div class="panel-head"><div><h2>Lançamento de produção</h2><p>Informe os veículos efetivamente produzidos em cada dia e turno.</p></div><span class="tag">${dias.length*ts.length} LANÇAMENTOS</span></div><form id="prod"><div class="table-scroll"><table><thead><tr><th>Turno</th>${dias.map(d=>`<th>${esc(d.slice(0,3))}</th>`).join('')}<th>Ideal/dia</th></tr></thead><tbody>${ts.map(t=>`<tr><td><b>${tnome(t)}</b></td>${dias.map((d,i)=>`<td><input aria-label="${tnome(t)} ${esc(d)}" type="number" step="1" min="0" required id="p_${t}_${i}" value="${esc(state.producao?.[t]?.[i]??'')}"></td>`).join('')}<td>${num(state.limites[t],0)}</td></tr>`).join('')}</tbody></table></div><div class="actions" style="margin-top:18px"><button class="btn" type="submit">Calcular e registrar produção</button><button class="btn alt" type="button" onclick="fillIdeal()">Preencher capacidade ideal</button></div></form></section><div class="grid">${card('Produção diária',num(state.diaria),'Veículos / dia')}${card('Projeção mensal',num(state.mensal),'Veículos / mês')}${card('Eficiência',pct(state.eficiencia),esc(state.classificacao||'Sem classificação'))}${card('Capacidade ideal',num(state.capacidade,0),'Veículos / mês')}</div><section class="panel"><h2>Desempenho dos turnos</h2>${bars()}<div class="actions"><button class="btn alt" onclick="report('operacional','txt')">Gerar TXT</button><button class="btn alt" onclick="report('operacional','json')">Gerar JSON</button></div></section>`}
function sector(s){let extra=s==='estoque'?card('Custo de insumos por veículo',money(state.insumos),'Dados retornados pelo Estoque'):s==='financeiro'?card('Lucro mensal',money(state.lucro),'Dados retornados pelo Financeiro'):s==='rh'?card('Funcionários',num(state.funcionarios,0),'Quando o RH retorna a lista de funcionários'):'';return head(nomes[s],descr[s],'DEPARTAMENTOS')+(s==='operacional'?opform():`<div class="grid">${extra}${card('Produção diária de referência',num(state.diaria),'Operacional · quando disponível')}${card('Produção mensal de referência',num(state.mensal),'Operacional · quando disponível')}</div><div class="note">Este painel usa o menu real do setor, sem reproduzir as regras de negócio. Ao voltar ao menu principal, os resultados retornados ficam disponíveis aos demais setores.</div><section class="panel"><div class="panel-head"><div><h2>Relatórios do setor</h2><p>Utiliza o modelo compartilhado quando a função retorna o caminho do arquivo.</p></div>${status(s)}</div><div class="actions"><button class="btn alt" onclick="report('${s}','txt')">Gerar TXT</button><button class="btn alt" onclick="report('${s}','json')">Gerar JSON</button></div></section>`)+consolePanel(s)}
async function reports(){let fs=await api('arquivos');if(page!=='relatorios')return;$('main').innerHTML=head('Central de relatórios','Consulte os arquivos TXT e JSON efetivamente gerados pelo sistema.')+`<section class="panel"><div class="panel-head"><div><h2>Documentos disponíveis</h2><p>Origem: pasta relatorios/</p></div><span class="tag">${fs.length} ARQUIVOS</span></div>${fs.length?fs.map(f=>`<div class="row"><div><div class="file">${esc(f.nome)}</div><small>${num(f.bytes/1024,1)} KB</small></div><div class="actions"><a class="btn small alt" href="/arquivo/${encodeURIComponent(f.nome)}" style="text-decoration:none" target="_blank" rel="noopener">Visualizar relatório ↗</a><a class="filelink" style="font-size:12px" href="/download/${encodeURIComponent(f.nome)}">Baixar</a></div></div>`).join(''):'<div class="empty">Nenhum relatório encontrado. Gere um arquivo dentro de um dos setores.</div>'}</section>`}
async function render(){if(page==='relatorios'){await reports();return}$('main').innerHTML=page==='dashboard'?dash():sector(page);if($('answer'))$('answer').onsubmit=send;if($('prod'))$('prod').onsubmit=calculate;syncConsole()}
async function go(p){if(busy&&p!==page){notify('Finalize o menu em execução antes de trocar de tela.');return}page=p;logs='';prompt='';$('crumb').textContent=nomes[p];document.querySelectorAll('#nav button').forEach(b=>b.classList.toggle('sel',b.dataset.page===p));try{await refresh();await render()}catch(e){notify(e.message)}}
function syncConsole(){if(!$('log'))return;let l=$('log');let text=logs||'Nenhuma operação iniciada. Clique em Iniciar menu para usar o módulo.';if(l.textContent!==text){l.textContent=text;l.scrollTop=l.scrollHeight}$('prompt').textContent=prompt;$('start').disabled=busy;$('cancel').disabled=!waiting;$('response').disabled=!waiting;$('send').disabled=!waiting;if(waiting&&document.activeElement!==$('response'))$('response').focus()}
async function start(s){try{logs='';prompt='';busy=true;syncConsole();await api('iniciar',{setor:s});await poll()}catch(e){busy=false;syncConsole();notify(e.message)}}
async function send(e){e.preventDefault();if(!waiting)return;let v=$('response').value;try{waiting=false;syncConsole();await api('responder',{resposta:v});$('response').value='';prompt='';await poll()}catch(e){notify(e.message)}}
async function cancelMenu(){try{await api('cancelar',{});waiting=false;syncConsole()}catch(e){notify(e.message)}}
async function poll(){if(polling)return;polling=true;try{let r=await api('eventos');let old=busy;busy=!!r.ativo;waiting=r.esperando;for(let e of r.eventos){if(e.tipo==='pergunta'){prompt=e.texto;logs+=e.texto}else if(e.tipo==='fim'||e.tipo==='erro'){logs+='\n'+e.texto+'\n';prompt=''}else logs+=e.texto}if(logs.length>160000)logs=logs.slice(-160000);if(old&&!busy){await refresh();await render()}syncConsole()}catch(e){if(busy)notify(e.message)}finally{polling=false}}
function fillIdeal(){for(let t of state.nomes_turnos)state.dias.forEach((_,i)=>{$('p_'+t+'_'+i).value=state.limites[t]})}
async function calculate(e){e.preventDefault();let prod={};for(let t of state.nomes_turnos){prod[t]=state.dias.map((_,i)=>Number($('p_'+t+'_'+i).value))}try{let r=await api('producao',{producao:prod,confirmado:false});if(r.confirmar){if(!confirm('Valores acima da capacidade:\n'+r.confirmar.join('\n')+'\nConfirmar lançamento?'))return;await api('producao',{producao:prod,confirmado:true})}await refresh();await render();notify('Produção calculada e disponibilizada aos demais setores.')}catch(e){notify(e.message)}}
async function report(s,f){try{let r=await api('relatorio',{setor:s,formato:f});notify('Relatório salvo: '+r.arquivo)}catch(e){notify(e.message)}}
document.querySelectorAll('#nav button').forEach(b=>b.onclick=()=>go(b.dataset.page));go('dashboard');setInterval(()=>{if(busy)poll()},350);
</script></body></html>'''


# A visualização é gerada em memória. Os arquivos TXT/JSON originais não mudam.
NOMES_RELATORIOS = {"operacional": "Operacional", "estoque": "Estoque", "financeiro": "Financeiro", "rh": "Recursos Humanos"}


def visualizar_relatorio(nome, texto):
    """Transforma um relatório existente em uma página HTML para leitura e impressão."""
    import html
    import re
    from urllib.parse import quote

    def esc(valor):
        return html.escape(str(valor), quote=True)

    def rotulo(valor):
        return str(valor).replace('_', ' ').strip().capitalize()

    def valor_html(valor):
        if valor is None:
            return 'Indisponível'
        if isinstance(valor, bool):
            return 'Sim' if valor else 'Não'
        if isinstance(valor, float) and math.isfinite(valor):
            valor = f'{valor:,.2f}'.replace(',', '\u0001').replace('.', ',').replace('\u0001', '.')
        return esc(valor)

    def tabela(cabecalhos, linhas):
        return ('<div class="scroll"><table><thead><tr>' + ''.join(f'<th>{esc(c)}</th>' for c in cabecalhos)
                + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{valor_html(v)}</td>' for v in linha) + '</tr>' for linha in linhas) + '</tbody></table></div>')

    def pares(campos):
        return '<dl class="metrics">' + ''.join(f'<div class="metric"><dt>{esc(k)}</dt><dd>{valor_html(v)}</dd></div>' for k,v in campos) + '</dl>'

    def bloco_json(obj, nivel=0):
        if isinstance(obj, dict):
            if not obj:
                return '<p class="muted">Sem dados.</p>'
            # Tabela semanal quando os dados seguem a estrutura oficial do Operacional.
            if set(obj) == set(cfg.TURNOS) and all(isinstance(obj[t], list) and len(obj[t]) == len(cfg.DIAS_OPERACAO) and all(not isinstance(v, (dict, list)) for v in obj[t]) for t in cfg.TURNOS):
                return tabela(['Turno', *cfg.DIAS_OPERACAO], [[rotulo(t), *obj[t]] for t in cfg.TURNOS])
            simples = [(rotulo(k), v) for k,v in obj.items() if not isinstance(v, (dict,list))]
            partes = [pares(simples)] if simples else []
            for k,v in obj.items():
                if isinstance(v, (dict,list)):
                    partes.append(f'<div class="sub"><h3>{esc(rotulo(k))}</h3>{bloco_json(v,nivel+1)}</div>')
            return ''.join(partes)
        if isinstance(obj, list):
            if not obj:
                return '<p class="muted">Lista vazia.</p>'
            if all(isinstance(v,dict) and all(not isinstance(x,(dict,list)) for x in v.values()) for v in obj):
                chaves = list(dict.fromkeys(k for item in obj for k in item))
                if chaves:
                    return tabela([rotulo(k) for k in chaves], [[item.get(k) for k in chaves] for item in obj])
            if all(not isinstance(v, (dict,list)) for v in obj):
                return '<div class="chips">' + ''.join(f'<span>{valor_html(v)}</span>' for v in obj) + '</div>'
            return ''.join(f'<div class="sub"><h3>Registro {i}</h3>{bloco_json(v,nivel+1)}</div>' for i,v in enumerate(obj,1))
        return f'<p>{valor_html(obj)}</p>'

    def conteudo_txt(linhas):
        partes, campos, i = [], [], 0
        def descarregar():
            if campos:
                partes.append(pares(campos)); campos.clear()
        while i < len(linhas):
            linha = linhas[i].strip()
            if not linha:
                descarregar(); i += 1; continue
            if re.fullmatch(r'[-=]{3,}', linha):
                i += 1; continue
            if linha.startswith('---') and linha.endswith('---'):
                descarregar()
                partes.append(f'<h3 class="subheading">{esc(linha.strip("- "))}</h3>')
            elif '|' in linha and ':' not in linha:
                colunas = [v.strip() for v in linha.strip('|').split('|')]
                linhas_tab = []
                j = i+1
                while j < len(linhas):
                    seguinte = linhas[j].strip()
                    if not seguinte or '|' not in seguinte or ':' in seguinte:
                        break
                    celulas = [v.strip() for v in seguinte.strip('|').split('|')]
                    if len(celulas) != len(colunas):
                        break
                    if not all(re.fullmatch(r'[-= :]+', v or ' ') for v in celulas):
                        linhas_tab.append(celulas)
                    j += 1
                if linhas_tab:
                    descarregar(); partes.append(tabela(colunas, linhas_tab)); i = j; continue
                descarregar(); partes.append(f'<p class="linha">{esc(linha)}</p>')
            elif ':' in linha:
                chave, valor = linha.split(':', 1)
                if chave.strip() and valor.strip():
                    campos.append((chave.strip(), valor.strip()))
                else:
                    descarregar(); partes.append(f'<p class="linha">{esc(linha)}</p>')
            else:
                descarregar(); partes.append(f'<p class="linha">{esc(linha)}</p>')
            i += 1
        descarregar()
        return ''.join(partes) or '<p class="muted">Sem conteúdo nesta seção.</p>'

    formato = Path(nome).suffix[1:].upper()
    setor = nome.split('_',1)[0].lower()
    titulo = 'Relatório de gestão'
    data = 'Não informada'
    autores = 'Não informados'
    secoes = []
    if formato == 'JSON':
        try:
            obj = json.loads(texto)
        except ValueError:
            secoes.append(('Conteúdo original', f'<pre>{esc(texto)}</pre>'))
        else:
            if isinstance(obj,dict):
                setor = str(obj.get('modulo',setor)).lower()
                titulo = obj.get('titulo',titulo)
                data = obj.get('gerado_em',data)
                autores = obj.get('autores',autores)
                if isinstance(autores,list):
                    autores = ', '.join(map(str,autores))
                # Resumo primeiro; os demais dados originais continuam disponíveis.
                if 'resumo' in obj:
                    secoes.append(('Resumo e indicadores', bloco_json(obj['resumo'])))
                if 'dados' in obj:
                    secoes.append(('Dados registrados', bloco_json(obj['dados'])))
                outros = {k:v for k,v in obj.items() if k not in ('empresa','modulo','titulo','gerado_em','autores','dados','resumo')}
                if outros:
                    secoes.append(('Informações adicionais', bloco_json(outros)))
            else:
                secoes.append(('Dados registrados', bloco_json(obj)))
    else:
        linhas = texto.splitlines()
        atual, grupo = None, []
        for linha in linhas:
            limpa = linha.strip()
            if re.fullmatch(r'=+', limpa):
                continue
            if atual is None and limpa.upper().startswith('CARANGOS S/A - RELATÓRIO'):
                partes = limpa.split(' - ',2)
                titulo = partes[2].capitalize() if len(partes)>2 else limpa
                continue
            if atual is None and limpa.startswith('Gerado em:'):
                pedacos = re.split(r'\s+Autor\(es\):\s*', limpa.removeprefix('Gerado em:').strip(), maxsplit=1)
                data = pedacos[0]
                if len(pedacos)>1: autores = pedacos[1]
                continue
            match = re.match(r'^\[(\d+)\]\s*(.+)$', limpa)
            if match:
                if atual is not None or any(x.strip() for x in grupo):
                    secoes.append((atual or 'Informações gerais',conteudo_txt(grupo)))
                atual, grupo = match.group(2), []
            else:
                grupo.append(linha)
        if atual is not None or any(x.strip() for x in grupo):
            secoes.append((atual or 'Informações gerais',conteudo_txt(grupo)))
    setor_nome = NOMES_RELATORIOS.get(setor,rotulo(setor))
    corpo = ''.join(f'<section class="section"><header><span class="number">{i:02d}</span><h2>{esc(rotulo(t))}</h2></header>{c}</section>' for i,(t,c) in enumerate(secoes,1))
    if not corpo:
        corpo = '<section class="section"><p class="muted">Nenhuma seção de dados encontrada. Consulte o arquivo original.</p></section>'
    return f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(setor_nome)} | Carangos S/A</title><style>{CSS_RELATORIO}</style></head><body>
    <nav class="toolbar"><div class="brand"><span class="mark">C.</span><div><b>CARANGOS S/A</b><small>Central de relatórios</small></div></div><div class="actions"><a class="button secondary" href="/">Ir ao painel</a><a class="button secondary" href="/download/{quote(nome,safe='')}">Baixar {formato}</a><button class="button primary" onclick="window.print()">Imprimir / salvar PDF</button></div></nav>
    <main><article class="document"><div class="hero"><div class="overline">GESTÃO INDUSTRIAL / DOCUMENTO GERENCIAL</div><span class="badge">{esc(setor_nome)} · {formato}</span><h1>{esc(titulo)}</h1><p>Relatório do setor de {esc(setor_nome)} · Carangos S/A</p><div class="metadata"><div><small>GERADO EM</small><b>{esc(data)}</b></div><div><small>RESPONSÁVEL(IS)</small><b>{esc(autores)}</b></div></div></div>
    <div class="intro"><span>RELATÓRIO DE GESTÃO</span><span>{len(secoes):02d} SEÇÕES</span></div>{corpo}<footer><strong>CARANGOS S/A</strong><span>Projeto acadêmico · Visualização do arquivo original</span><small>{esc(nome)}</small></footer></article><p class="note">Os dados são lidos do arquivo original. Valores decimais JSON podem ser arredondados apenas nesta visualização. Baixe o original para consultar toda a precisão.</p></main></body></html>'''


CSS_RELATORIO = '''
:root{--nav:#102c43;--blue:#1768ba;--teal:#0d8d80;--ink:#19344b;--muted:#62788b;--line:#dce6ef;--bg:#edf3f8}*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 'Segoe UI',Arial,sans-serif}.toolbar{display:flex;justify-content:space-between;align-items:center;gap:16px;padding:15px max(24px,calc((100vw - 1120px)/2));background:#fff;border-bottom:1px solid var(--line);position:sticky;top:0;z-index:5}.brand{display:flex;align-items:center;gap:10px;white-space:nowrap}.mark{display:grid;place-items:center;background:var(--blue);color:#fff;width:42px;height:42px;border-radius:10px;font-size:25px;font-weight:800}.brand b{letter-spacing:.6px}.brand small{display:block;color:var(--muted);font-size:11px}.actions{display:flex;gap:8px;flex-wrap:wrap}.button{font:600 13px 'Segoe UI',Arial,sans-serif;text-decoration:none;border-radius:8px;padding:11px 14px;border:1px solid var(--line);cursor:pointer}.primary{background:var(--blue);color:white;border-color:var(--blue)}.secondary{color:var(--ink);background:white}.button:hover{filter:brightness(.96)}main{max-width:1120px;margin:26px auto;padding:0 20px}.document{background:#fff;border:1px solid var(--line);border-radius:17px;overflow:hidden;box-shadow:0 12px 35px #19344b0b}.hero{position:relative;background:linear-gradient(115deg,#102c43,#1c5277);color:white;padding:36px 36px 30px;border-bottom:5px solid #25b3a2}.overline{font-size:11px;color:#a6d1ee;letter-spacing:1.9px;font-weight:700;margin-bottom:25px}.badge{display:inline-block;background:#ffffff18;border:1px solid #ffffff44;border-radius:6px;padding:5px 10px;font-size:12px;font-weight:650}h1{font-size:clamp(26px,4vw,40px);line-height:1.15;margin:13px 0 5px;letter-spacing:-1px;overflow-wrap:anywhere}.hero p{color:#d1e4f2;margin:0}.metadata{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:26px;padding-top:16px;border-top:1px solid #ffffff33}.metadata small{display:block;color:#a6d1ee;letter-spacing:1.2px;font-size:10px}.metadata b{display:block;font-size:14px;margin-top:4px;overflow-wrap:anywhere}.intro{display:flex;justify-content:space-between;padding:22px 36px 0;color:var(--muted);font-size:10px;font-weight:800;letter-spacing:1.5px}.section{padding:24px 36px 28px;border-bottom:1px solid var(--line)}.section>header{display:flex;align-items:center;gap:12px;margin-bottom:18px}.number{background:#e5f1fd;color:var(--blue);font-size:13px;font-weight:800;padding:8px 10px;border-radius:7px}h2{font-size:21px;margin:0;letter-spacing:-.3px}h3{font-size:15px;margin:0 0 12px}.subheading{margin:22px 0 10px;padding:7px 10px;border-left:4px solid var(--teal);background:#eef8f6;color:#126b63}.sub{margin:18px 0 0;padding:16px;border:1px solid var(--line);border-radius:10px}.sub .sub{background:#f9fbfd}.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,205px),1fr));gap:10px;margin:10px 0 0}.metric{background:#f4f8fc;border:1px solid #e5edf5;border-radius:9px;padding:13px 15px;min-width:0;break-inside:avoid}.metric dt{font-size:11px;color:var(--muted);font-weight:650;margin-bottom:4px}.metric dd{font-size:16px;font-weight:700;margin:0;overflow-wrap:anywhere}.scroll{overflow:auto;border:1px solid var(--line);border-radius:9px;margin-top:12px}table{width:100%;border-collapse:collapse;text-align:left}th{background:#174a70;color:white;font-size:12px;padding:12px 14px;white-space:nowrap}td{padding:11px 14px;border-bottom:1px solid var(--line);font-variant-numeric:tabular-nums;overflow-wrap:anywhere}tr:nth-child(even){background:#f4f8fc}tr:last-child td{border-bottom:0}.chips{display:flex;gap:8px;flex-wrap:wrap}.chips span{padding:6px 11px;border:1px solid var(--line);border-radius:6px;background:#f6f9fc}.linha{padding:5px 0;margin:0;white-space:pre-wrap;overflow-wrap:anywhere}.muted,.note{color:var(--muted)}pre{white-space:pre-wrap;overflow-wrap:anywhere}footer{padding:22px 36px;background:#f7fafd;display:flex;gap:4px;flex-direction:column;color:var(--muted);font-size:12px}footer strong{color:var(--nav);letter-spacing:.8px}footer small{overflow-wrap:anywhere}.note{font-size:12px;text-align:center;padding:4px 12px}@media(max-width:650px){.toolbar{position:static;align-items:flex-start;flex-direction:column;padding:12px}.hero,.section,footer{padding:20px}.intro{padding:15px 20px 0}.metadata{grid-template-columns:1fr}main{margin:12px auto;padding:0 8px}.metric dd{font-size:15px}}@media print{@page{margin:14mm;size:A4}body{background:white;font-size:11px;print-color-adjust:exact;-webkit-print-color-adjust:exact}.toolbar,.note{display:none}main{margin:0;padding:0;max-width:none}.document{border:0;border-radius:0;box-shadow:none;overflow:visible}.hero{padding:20px}.hero h1{font-size:28px}.section{padding:14px 0}.intro{padding:14px 0 0}.section>header,h3{break-after:avoid}.metric{padding:9px}.metric dd{font-size:12px}.metrics{grid-template-columns:repeat(3,minmax(0,1fr))}.scroll{overflow:visible}table{font-size:10px;table-layout:fixed}th,td{padding:6px;white-space:normal;overflow-wrap:anywhere}tr{break-inside:avoid}thead{display:table-header-group}footer{padding:12px 0}}
'''


def criar_servidor(sistema, porta=0):
    """Cria um servidor HTTP acessível apenas neste computador."""
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, formato, *args):
            return None

        def enviar(self, conteudo, tipo, status=200):
            self.send_response(status)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(conteudo)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(conteudo)

        def resposta(self, dados, status=200):
            self.enviar(json.dumps(dados, ensure_ascii=False, allow_nan=False).encode("utf-8"), "application/json; charset=utf-8", status)

        def host_valido(self):
            return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

        def do_GET(self):
            from urllib.parse import unquote
            if not self.host_valido():
                self.resposta({"erro": "Acesso local obrigatório."}, 403)
                return
            rota = urlsplit(self.path).path
            try:
                if rota == "/":
                    self.enviar(HTML.replace("__TOKEN__", sistema.token).encode("utf-8"), "text/html; charset=utf-8")
                elif rota == "/api/estado":
                    self.resposta(sistema.estado())
                elif rota == "/api/eventos":
                    self.resposta(sistema.ler_eventos())
                elif rota == "/api/arquivos":
                    self.resposta(sistema.arquivos())
                elif rota.startswith(("/arquivo/", "/download/")):
                    nome = unquote(rota.split("/", 2)[2])
                    if nome not in {f["nome"] for f in sistema.arquivos()}:
                        self.resposta({"erro": "Arquivo não encontrado."}, 404)
                        return
                    original = (PASTA_RELATORIOS / nome).read_bytes()
                    if rota.startswith("/download/"):
                        self.send_response(200)
                        from urllib.parse import quote
                        self.send_header("Content-Type", "application/octet-stream")
                        self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(nome, safe=""))
                        self.send_header("Content-Length", str(len(original)))
                        self.send_header("Cache-Control", "no-store")
                        self.send_header("X-Content-Type-Options", "nosniff")
                        self.end_headers()
                        self.wfile.write(original)
                    else:
                        pagina = visualizar_relatorio(nome, original.decode("utf-8-sig", errors="replace"))
                        self.enviar(pagina.encode("utf-8"), "text/html; charset=utf-8")
                else:
                    self.resposta({"erro": "Página não encontrada."}, 404)
            except (OSError, TypeError, ValueError, KeyError) as erro:
                self.resposta({"erro": str(erro)}, 400)

        def do_POST(self):
            if not self.host_valido() or self.headers.get("X-Carangos-Token") != sistema.token:
                self.resposta({"erro": "Sessão inválida."}, 403)
                return
            try:
                tamanho = int(self.headers.get("Content-Length", "0"))
                if not 0 < tamanho <= 65536:
                    raise ValueError("Requisição inválida.")
                dados = json.loads(self.rfile.read(tamanho))
                if not isinstance(dados, dict):
                    raise ValueError("Entrada inválida.")
                rota = urlsplit(self.path).path
                if rota == "/api/producao":
                    resultado = sistema.calcular_producao(dados["producao"], dados.get("confirmado", False))
                elif rota == "/api/iniciar":
                    sistema.iniciar(dados["setor"])
                    resultado = {"ok": True}
                elif rota == "/api/responder":
                    sistema.responder(dados["resposta"])
                    resultado = {"ok": True}
                elif rota == "/api/cancelar":
                    sistema.cancelar()
                    resultado = {"ok": True}
                elif rota == "/api/relatorio":
                    resultado = sistema.relatorio(dados["setor"], dados["formato"])
                else:
                    self.resposta({"erro": "Operação não encontrada."}, 404)
                    return
                self.resposta(resultado)
            except Exception as erro:
                self.resposta({"erro": f"{type(erro).__name__}: {erro}"}, 400)

    return ThreadingHTTPServer(("127.0.0.1", porta), Handler)


def iniciar_frontend():
    """Abre o painel local no navegador; Ctrl+C encerra o servidor."""
    sistema = Sistema()
    with criar_servidor(sistema) as servidor:
        endereco = f"http://127.0.0.1:{servidor.server_port}/"
        print(f"Carangos S/A — painel local: {endereco}")
        print("Para encerrar, pressione Ctrl+C neste terminal.")
        webbrowser.open(endereco)
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            print("\nInterface encerrada.")


if __name__ == "__main__":
    iniciar_frontend()

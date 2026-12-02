import streamlit as st
import streamlit.components.v1 as components
import sqlite3
import json
import hmac
from datetime import datetime, date
import time

# --- CONFIGURAÇÃO DA PÁGINA ---
st.set_page_config(
    page_title="Púlpito Pro | Esboços de Pregação",
    page_icon="📖",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ==========================================
# SISTEMA DE AUTENTICAÇÃO (LOGIN)
# ==========================================
def verificar_login():
    """Retorna True se o usuário estiver autenticado."""
    if st.session_state.get("autenticado", False):
        return True

    # Tenta ler os Secrets da hospedagem; se não existir secrets.toml local, usa o padrão
    try:
        usuario_correto = st.secrets.get("APP_USER", "pastor")
        senha_correta = st.secrets.get("APP_PASSWORD", "123456")
    except Exception:
        usuario_correto = "pastor"
        senha_correta = "123456"
    st.markdown("""
        <style>
        .login-container {
            max-width: 420px;
            margin: 60px auto 20px auto;
            padding: 35px;
            border-radius: 16px;
            background: linear-gradient(145deg, #0F172A, #1E293B);
            color: #F8FAFC;
            text-align: center;
            box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.25);
        }
        </style>
        <div class="login-container">
            <div style="font-size: 3rem; margin-bottom: 10px;">📖</div>
            <h2 style="margin: 0; color: #F8FAFC;">Púlpito Pro</h2>
            <p style="color: #94A3B8; font-size: 0.95rem; margin-top: 5px;">
                Acesso restrito aos esboços e cronômetro
            </p>
        </div>
    """, unsafe_allow_html=True)

    col_esq, col_centro, col_dir = st.columns([1, 1.4, 1])
    with col_centro:
        with st.form("form_login"):
            usuario_digitado = st.text_input("Usuário", placeholder="Digite seu usuário")
            senha_digitada = st.text_input("Senha", type="password", placeholder="Digite sua senha")
            entrar = st.form_submit_button("🔐 Entrar no Sistema", use_container_width=True, type="primary")

            if entrar:
                user_ok = hmac.compare_digest(usuario_digitado.strip(), str(usuario_correto))
                pass_ok = hmac.compare_digest(senha_digitada, str(senha_correta))
                if user_ok and pass_ok:
                    st.session_state["autenticado"] = True
                    st.rerun()
                else:
                    st.error("Usuário ou senha incorretos.")

    return False

# Interrompe a execução do restante do app até o login ser validado
if not verificar_login():
    st.stop()


# --- ESTILIZAÇÃO CSS CUSTOMIZADA ---
st.markdown("""
    <style>
    .main-header {font-size: 2.2rem; font-weight: 700; color: #1E3A8A; margin-bottom: 0.5rem;}
    .sub-header {font-size: 1.1rem; color: #64748B; margin-bottom: 1.5rem;}
    
    /* Relógio fixo no topo durante a rolagem */
    div[data-testid="stVerticalBlock"] > div:has(.sticky-timer-wrapper) {
        position: sticky;
        top: 2.8rem;
        z-index: 999;
        background-color: transparent;
    }

    .timer-box {
        background: linear-gradient(135deg, #0F172A 0%, #1E293B 100%);
        color: #F8FAFC;
        padding: 18px 25px;
        border-radius: 14px;
        text-align: center;
        box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.35);
        border: 2px solid #334155;
        margin-bottom: 15px;
        transition: all 0.3s ease;
    }
    .timer-box-warning {
        background: linear-gradient(135deg, #451A03 0%, #78350F 100%);
        border: 2px solid #F59E0B;
        box-shadow: 0 0 25px rgba(245, 158, 11, 0.5);
    }
    .timer-box-danger {
        background: linear-gradient(135deg, #450A0A 0%, #7F1D1D 100%);
        border: 2px solid #EF4444;
        box-shadow: 0 0 25px rgba(239, 68, 68, 0.6);
    }
    .timer-digits {
        font-size: 3.8rem;
        font-weight: 800;
        font-family: 'Courier New', monospace;
        letter-spacing: 3px;
        line-height: 1.1;
    }
    .timer-warning {color: #FBBF24; animation: pulse 1.2s infinite;}
    .timer-danger {color: #F87171; animation: pulse 0.8s infinite;}
    
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.55; }
    }

    .sermon-card {
        background-color: #F8FAFC;
        color: #0F172A;
        padding: 30px;
        border-radius: 12px;
        border-left: 6px solid #1E3A8A;
        font-size: 1.25rem;
        line-height: 1.8;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
    }
    </style>
""", unsafe_allow_html=True)

# --- FUNÇÃO DE ALERTA SONORO DISCRETO (WEB AUDIO API) ---
def tocar_alerta_sonoro(tipo="aviso"):
    freq = 660 if tipo == "aviso" else 880
    components.html(f"""
        <script>
        try {{
            const ctx = new (window.AudioContext || window.webkitAudioContext)();
            const osc = ctx.createOscillator();
            const gain = ctx.createGain();
            osc.type = 'sine';
            osc.frequency.setValueAtTime({freq}, ctx.currentTime);
            gain.gain.setValueAtTime(0.15, ctx.currentTime);
            gain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.8);
            osc.connect(gain);
            gain.connect(ctx.destination);
            osc.start();
            osc.stop(ctx.currentTime + 0.8);
        }} catch (e) {{ console.log(e); }}
        </script>
    """, height=0, width=0)

# --- BANCO DE DADOS (SQLITE) ---
def init_db():
    conn = sqlite3.connect('sermoes.db')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS esbocos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            texto_base TEXT NOT NULL,
            tema TEXT,
            data_pregacao TEXT,
            duracao_estimada INTEGER,
            introducao TEXT,
            desenvolvimento TEXT,
            conclusao TEXT,
            status TEXT DEFAULT 'Rascunho'
        )
    ''')
    conn.commit()
    conn.close()

def adicionar_esboco(titulo, texto_base, tema, data_pregacao, duracao, intro, desenv, concl, status):
    conn = sqlite3.connect('sermoes.db')
    c = conn.cursor()
    c.execute('''
        INSERT INTO esbocos (titulo, texto_base, tema, data_pregacao, duracao_estimada, introducao, desenvolvimento, conclusao, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (titulo, texto_base, tema, str(data_pregacao), duracao, intro, desenv, concl, status))
    conn.commit()
    conn.close()

def editar_esboco(esboco_id, titulo, texto_base, tema, data_pregacao, duracao, intro, desenv, concl, status):
    conn = sqlite3.connect('sermoes.db')
    c = conn.cursor()
    c.execute('''
        UPDATE esbocos 
        SET titulo=?, texto_base=?, tema=?, data_pregacao=?, duracao_estimada=?, introducao=?, desenvolvimento=?, conclusao=?, status=?
        WHERE id=?
    ''', (titulo, texto_base, tema, str(data_pregacao), duracao, intro, desenv, concl, status, esboco_id))
    conn.commit()
    conn.close()

def listar_esbocos():
    conn = sqlite3.connect('sermoes.db')
    c = conn.cursor()
    c.execute('SELECT * FROM esbocos ORDER BY id DESC')
    dados = c.fetchall()
    conn.close()
    return dados

def atualizar_status(esboco_id, novo_status):
    conn = sqlite3.connect('sermoes.db')
    c = conn.cursor()
    c.execute('UPDATE esbocos SET status = ? WHERE id = ?', (novo_status, esboco_id))
    conn.commit()
    conn.close()

def deletar_esboco(esboco_id):
    conn = sqlite3.connect('sermoes.db')
    c = conn.cursor()
    c.execute('DELETE FROM esbocos WHERE id = ?', (esboco_id,))
    conn.commit()
    conn.close()

init_db()

# --- GERENCIAMENTO DE ESTADO DO TEMPORIZADOR ---
if 'timer_rodando' not in st.session_state:
    st.session_state.timer_rodando = False
if 'inicio_timestamp' not in st.session_state:
    st.session_state.inicio_timestamp = None
if 'hora_inicio_str' not in st.session_state:
    st.session_state.hora_inicio_str = "--:--:--"
if 'hora_termino_str' not in st.session_state:
    st.session_state.hora_termino_str = "--:--:--"
if 'tempo_decorrido_pausado' not in st.session_state:
    st.session_state.tempo_decorrido_pausado = 0
if 'alerta_5min_disparado' not in st.session_state:
    st.session_state.alerta_5min_disparado = False
if 'alerta_fim_disparado' not in st.session_state:
    st.session_state.alerta_fim_disparado = False

# --- NAVEGAÇÃO LATERAL ---
with st.sidebar:
    st.title("📖 Púlpito Pro")
    st.caption("Gestão de Mensagens & Cronômetro")
    st.divider()
    menu = st.radio(
        "Navegação",
        ["⏱️ Modo Púlpito (Timer)", "📊 Dashboard", "✍️ Novo Esboço", "📚 Biblioteca & Backup"]
    )
    st.divider()
    if st.button("🚪 Sair / Bloquear", use_container_width=True):
        st.session_state["autenticado"] = False
        st.rerun()

# ==========================================
# 1. MODO PÚLPITO (TEMPORIZADOR FIXO + ALERTA 5 MIN)
# ==========================================
if menu == "⏱️ Modo Púlpito (Timer)":
    esbocos = listar_esbocos()
    if not esbocos:
        st.warning("Cadastre um esboço primeiro na aba 'Novo Esboço' para utilizar o Modo Púlpito.")
    else:
        col_sel, col_btns = st.columns([2, 3])
        with col_sel:
            opcoes = {f"{e[1]} ({e[2]}) - {e[5]} min": e for e in esbocos}
            escolha = st.selectbox("Selecione a mensagem:", list(opcoes.keys()), label_visibility="collapsed")
            esboco_atual = opcoes[escolha]
            tempo_alvo_segundos = esboco_atual[5] * 60

        with col_btns:
            b1, b2, b3, b4 = st.columns(4)
            with b1:
                if st.button("▶️ Iniciar", use_container_width=True, type="primary"):
                    if not st.session_state.timer_rodando:
                        st.session_state.timer_rodando = True
                        st.session_state.inicio_timestamp = time.time() - st.session_state.tempo_decorrido_pausado
                        if st.session_state.hora_inicio_str == "--:--:--":
                            st.session_state.hora_inicio_str = datetime.now().strftime("%H:%M:%S")
                            st.session_state.hora_termino_str = "Em andamento..."
            with b2:
                if st.button("⏸️ Pausar", use_container_width=True):
                    if st.session_state.timer_rodando:
                        st.session_state.timer_rodando = False
                        st.session_state.tempo_decorrido_pausado = time.time() - st.session_state.inicio_timestamp
            with b3:
                if st.button("⏹️ Encerrar", use_container_width=True):
                    if st.session_state.timer_rodando or st.session_state.tempo_decorrido_pausado > 0:
                        if st.session_state.timer_rodando:
                            st.session_state.tempo_decorrido_pausado = time.time() - st.session_state.inicio_timestamp
                        st.session_state.timer_rodando = False
                        st.session_state.hora_termino_str = datetime.now().strftime("%H:%M:%S")
                        atualizar_status(esboco_atual[0], "Pregado")
                        st.toast("Pregação encerrada! Status atualizado para 'Pregado'.")
            with b4:
                if st.button("🔄 Zerar", use_container_width=True):
                    st.session_state.timer_rodando = False
                    st.session_state.inicio_timestamp = None
                    st.session_state.tempo_decorrido_pausado = 0
                    st.session_state.hora_inicio_str = "--:--:--"
                    st.session_state.hora_termino_str = "--:--:--"
                    st.session_state.alerta_5min_disparado = False
                    st.session_state.alerta_fim_disparado = False

        # --- FRAGMENTO DO RELÓGIO FIXO NO TOPO ---
        @st.fragment(run_every="1s" if st.session_state.timer_rodando else None)
        def relogio_fixo():
            if st.session_state.timer_rodando:
                decorrido = time.time() - st.session_state.inicio_timestamp
            else:
                decorrido = st.session_state.tempo_decorrido_pausado

            restante = tempo_alvo_segundos - decorrido
            sinal = "-" if restante < 0 else ""
            abs_restante = abs(int(restante))
            mins, secs = divmod(abs_restante, 60)
            horas, mins = divmod(mins, 60)

            cor_classe = ""
            box_classe = "timer-box"
            status_texto = "TEMPO RESTANTE"

            if 0 < restante <= 300:
                cor_classe = "timer-warning"
                box_classe = "timer-box timer-box-warning"
                status_texto = "⚠️ ATENÇÃO: FALTAM MENOS DE 5 MINUTOS!"
                if st.session_state.timer_rodando and not st.session_state.alerta_5min_disparado and tempo_alvo_segundos > 300:
                    st.session_state.alerta_5min_disparado = True
                    st.toast("⏰ Atenção! Faltam 5 minutos para o término do tempo!", icon="⚠️")
                    tocar_alerta_sonoro("aviso")

            elif restante <= 0:
                cor_classe = "timer-danger"
                box_classe = "timer-box timer-box-danger"
                status_texto = "🚨 TEMPO ESGOTADO"
                if st.session_state.timer_rodando and not st.session_state.alerta_fim_disparado:
                    st.session_state.alerta_fim_disparado = True
                    st.toast("🚨 O tempo previsto para a pregação encerrou!", icon="🚨")
                    tocar_alerta_sonoro("fim")

            tempo_formatado = f"{sinal}{horas:02d}:{mins:02d}:{secs:02d}" if horas > 0 else f"{sinal}{mins:02d}:{secs:02d}"
            hora_atual = datetime.now().strftime("%H:%M:%S")

            st.markdown(f"""
            <div class="sticky-timer-wrapper">
                <div class="{box_classe}">
                    <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap;">
                        <div style="text-align: left; font-size: 0.95rem; color: #CBD5E1;">
                            <div>🟢 <b>Início:</b> {st.session_state.hora_inicio_str}</div>
                            <div>🔴 <b>Término:</b> {st.session_state.hora_termino_str}</div>
                        </div>
                        <div>
                            <div style="font-size: 0.85rem; font-weight: 700; text-transform: uppercase; letter-spacing: 1.5px; color: #F8FAFC;">{status_texto}</div>
                            <div class="timer-digits {cor_classe}">{tempo_formatado}</div>
                        </div>
                        <div style="text-align: right; font-size: 0.95rem; color: #CBD5E1;">
                            <div>🕒 <b>Agora:</b> {hora_atual}</div>
                            <div>🎯 <b>Meta:</b> {esboco_atual[5]} min</div>
                        </div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        relogio_fixo()

        # --- CONTEÚDO DO ESBOÇO PARA LEITURA ---
        st.markdown(f"## 📖 {esboco_atual[1]} — *{esboco_atual[2]}*")
        st.markdown(f"""
        <div class="sermon-card">
            <h3>1. Introdução</h3>
            <p>{(esboco_atual[6] or 'Sem introdução cadastrada.').replace(chr(10), '<br>')}</p>
            <hr>
            <h3>2. Desenvolvimento</h3>
            <p>{(esboco_atual[7] or 'Sem desenvolvimento cadastrado.').replace(chr(10), '<br>')}</p>
            <hr>
            <h3>3. Conclusão</h3>
            <p>{(esboco_atual[8] or 'Sem conclusão cadastrada.').replace(chr(10), '<br>')}</p>
        </div>
        """, unsafe_allow_html=True)

# ==========================================
# 2. DASHBOARD
# ==========================================
elif menu == "📊 Dashboard":
    st.markdown('<div class="main-header">Visão Geral do Ministério</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Acompanhe seus esboços, séries e histórico de pregações.</div>', unsafe_allow_html=True)

    esbocos = listar_esbocos()
    total = len(esbocos)
    pregados = len([e for e in esbocos if e[9] == 'Pregado'])
    prontos = len([e for e in esbocos if e[9] == 'Pronto'])
    rascunhos = len([e for e in esbocos if e[9] == 'Rascunho'])

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total de Esboços", total)
    col2.metric("Prontos para Pregar", prontos)
    col3.metric("Já Pregados", pregados)
    col4.metric("Em Rascunho", rascunhos)

    st.divider()

    col_esq, col_dir = st.columns([2, 1])
    with col_esq:
        st.subheader("Últimos Esboços Criados")
        if esbocos:
            for e in esbocos[:5]:
                with st.expander(f"📖 {e[1]} ({e[2]}) — [{e[9]}]"):
                    st.write(f"**Tema/Série:** {e[3]} | **Data prevista:** {e[4]} | **Tempo alvo:** {e[5]} min")
                    st.write(f"**Introdução:** {(e[6] or '')[:150]}...")
        else:
            st.info("Nenhum esboço cadastrado ainda. Vá para 'Novo Esboço' para começar.")

    with col_dir:
        st.subheader("Distribuição por Status")
        if total > 0:
            st.bar_chart({"Rascunho": rascunhos, "Pronto": prontos, "Pregado": pregados})
        else:
            st.caption("Sem dados suficientes para exibir o gráfico.")

# ==========================================
# 3. NOVO ESBOÇO
# ==========================================
elif menu == "✍️ Novo Esboço":
    st.markdown('<div class="main-header">Criar Novo Esboço</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Estruture sua mensagem com clareza e defina o tempo ideal.</div>', unsafe_allow_html=True)

    with st.form("form_esboco", clear_on_submit=True):
        col1, col2 = st.columns([2, 1])
        with col1:
            titulo = st.text_input("Título da Mensagem *", placeholder="Ex: O Poder da Graça Transformadora")
            texto_base = st.text_input("Texto Bíblico Base *", placeholder="Ex: Efésios 2:1-10")
        with col2:
            tema = st.text_input("Série ou Tema", placeholder="Ex: Série Cartas de Paulo")
            data_pregacao = st.date_input("Data da Pregação", value=date.today())

        col3, col4 = st.columns(2)
        with col3:
            duracao = st.slider("Tempo Estimado (minutos)", min_value=5, max_value=90, value=40, step=5)
        with col4:
            status = st.selectbox("Status Inicial", ["Rascunho", "Pronto", "Pregado"])

        st.divider()
        introducao = st.text_area("1. Introdução (Gancho, Contexto e Proposição)", height=120)
        desenvolvimento = st.text_area("2. Desenvolvimento (Tópicos, Explicação e Ilustrações)", height=250)
        conclusao = st.text_area("3. Conclusão e Apelo", height=120)

        submitted = st.form_submit_button("💾 Salvar Esboço", use_container_width=True)

        if submitted:
            if not titulo or not texto_base:
                st.error("Por favor, preencha pelo menos o Título e o Texto Bíblico Base.")
            else:
                adicionar_esboco(titulo, texto_base, tema, data_pregacao, duracao, introducao, desenvolvimento, conclusao, status)
                st.success(f"Esboço '{titulo}' salvo com sucesso!")

# ==========================================
# 4. BIBLIOTECA, EDIÇÃO, UPLOAD E DOWNLOAD
# ==========================================
elif menu == "📚 Biblioteca & Backup":
    st.markdown('<div class="main-header">Biblioteca, Edição & Backup</div>', unsafe_allow_html=True)
    esbocos = listar_esbocos()

    with st.expander("📤 Importar (Upload) ou Exportar Todos os Sermões", expanded=False):
        col_up, col_down = st.columns(2)

        with col_up:
            st.subheader("📥 Upload de Esboço")
            arquivo_up = st.file_uploader(
                "Envie um arquivo .json (backup) ou .txt",
                type=["json", "txt"]
            )
            if arquivo_up is not None:
                if st.button("Confirmar Importação", type="primary"):
                    try:
                        conteudo_str = arquivo_up.read().decode("utf-8")
                        if arquivo_up.name.endswith(".json"):
                            dados_json = json.loads(conteudo_str)
                            if isinstance(dados_json, dict):
                                dados_json = [dados_json]
                            for item in dados_json:
                                adicionar_esboco(
                                    item.get("titulo", "Sem Título"),
                                    item.get("texto_base", "Texto não informado"),
                                    item.get("tema", ""),
                                    item.get("data_pregacao", str(date.today())),
                                    int(item.get("duracao_estimada", 40)),
                                    item.get("introducao", ""),
                                    item.get("desenvolvimento", ""),
                                    item.get("conclusao", ""),
                                    item.get("status", "Rascunho")
                                )
                            st.success(f"{len(dados_json)} esboço(s) importado(s) com sucesso!")
                            time.sleep(1)
                            st.rerun()
                        else:
                            nome_limpo = arquivo_up.name.rsplit(".", 1)[0]
                            adicionar_esboco(
                                nome_limpo, "Importado de TXT", "Importação",
                                str(date.today()), 40, "", conteudo_str, "", "Rascunho"
                            )
                            st.success(f"Arquivo '{arquivo_up.name}' importado como novo esboço!")
                            time.sleep(1)
                            st.rerun()
                    except Exception as ex:
                        st.error(f"Erro ao importar arquivo: {ex}")

        with col_down:
            st.subheader("📦 Backup Completo")
            st.write("Baixe todos os seus sermões salvos em um único arquivo JSON.")
            if esbocos:
                lista_export = [
                    {
                        "titulo": e[1], "texto_base": e[2], "tema": e[3],
                        "data_pregacao": e[4], "duracao_estimada": e[5],
                        "introducao": e[6], "desenvolvimento": e[7],
                        "conclusao": e[8], "status": e[9]
                    }
                    for e in esbocos
                ]
                json_completo = json.dumps(lista_export, ensure_ascii=False, indent=2)
                st.download_button(
                    label="⬇️ Baixar Todos os Sermões (.JSON)",
                    data=json_completo,
                    file_name=f"backup_sermoes_{date.today()}.json",
                    mime="application/json",
                    use_container_width=True
                )
            else:
                st.info("Nenhum sermão disponível para backup.")

    st.divider()

    busca = st.text_input("🔍 Buscar por título, texto bíblico ou tema:")
    filtrados = [
        e for e in esbocos
        if busca.lower() in e[1].lower() or busca.lower() in e[2].lower() or busca.lower() in (e[3] or "").lower()
    ]

    if not filtrados:
        st.info("Nenhum esboço encontrado.")
    else:
        for e in filtrados:
            with st.container(border=True):
                c1, c2, c3, c4 = st.columns([4, 1.5, 1.5, 1])
                with c1:
                    st.subheader(e[1])
                    st.caption(f"📖 {e[2]} | 🏷️ {e[3] or 'Sem tema'} | 📅 {e[4]} | ⏱️ {e[5]} min | Status: **{e[9]}**")

                with c2:
                    texto_txt = (
                        f"TÍTULO: {e[1]}\n"
                        f"TEXTO BASE: {e[2]}\n"
                        f"TEMA/SÉRIE: {e[3] or '-'}\n"
                        f"DATA: {e[4]} | TEMPO ESTIMADO: {e[5]} min\n"
                        f"{'='*50}\n\n"
                        f"1. INTRODUÇÃO\n{e[6] or ''}\n\n"
                        f"2. DESENVOLVIMENTO\n{e[7] or ''}\n\n"
                        f"3. CONCLUSÃO\n{e[8] or ''}\n"
                    )
                    st.download_button(
                        label="⬇️ Baixar TXT",
                        data=texto_txt,
                        file_name=f"{e[1].replace(' ', '_')}.txt",
                        mime="text/plain",
                        key=f"dl_txt_{e[0]}",
                        use_container_width=True
                    )

                with c3:
                    dados_ind = json.dumps({
                        "titulo": e[1], "texto_base": e[2], "tema": e[3],
                        "data_pregacao": e[4], "duracao_estimada": e[5],
                        "introducao": e[6], "desenvolvimento": e[7],
                        "conclusao": e[8], "status": e[9]
                    }, ensure_ascii=False, indent=2)
                    st.download_button(
                        label="⬇️ Baixar JSON",
                        data=dados_ind,
                        file_name=f"{e[1].replace(' ', '_')}.json",
                        mime="application/json",
                        key=f"dl_json_{e[0]}",
                        use_container_width=True
                    )

                with c4:
                    if st.button("🗑️ Excluir", key=f"del_{e[0]}", use_container_width=True):
                        deletar_esboco(e[0])
                        st.rerun()

                with st.expander("✏️ Editar este Esboço"):
                    with st.form(key=f"edit_form_{e[0]}"):
                        ec1, ec2 = st.columns([2, 1])
                        with ec1:
                            ed_titulo = st.text_input("Título *", value=e[1])
                            ed_texto = st.text_input("Texto Bíblico Base *", value=e[2])
                        with ec2:
                            ed_tema = st.text_input("Série ou Tema", value=e[3] or "")
                            try:
                                data_val = datetime.strptime(e[4], "%Y-%m-%d").date()
                            except Exception:
                                data_val = date.today()
                            ed_data = st.date_input("Data da Pregação", value=data_val)

                        ec3, ec4 = st.columns(2)
                        with ec3:
                            ed_duracao = st.slider("Tempo Estimado (min)", 5, 90, int(e[5]), 5)
                        with ec4:
                            lista_status = ["Rascunho", "Pronto", "Pregado"]
                            idx_st = lista_status.index(e[9]) if e[9] in lista_status else 0
                            ed_status = st.selectbox("Status", lista_status, index=idx_st)

                        ed_intro = st.text_area("1. Introdução", value=e[6] or "", height=110)
                        ed_desenv = st.text_area("2. Desenvolvimento", value=e[7] or "", height=220)
                        ed_concl = st.text_area("3. Conclusão", value=e[8] or "", height=110)

                        if st.form_submit_button("💾 Salvar Alterações", type="primary", use_container_width=True):
                            if not ed_titulo or not ed_texto:
                                st.error("Título e Texto Bíblico Base são obrigatórios.")
                            else:
                                editar_esboco(
                                    e[0], ed_titulo, ed_texto, ed_tema, ed_data,
                                    ed_duracao, ed_intro, ed_desenv, ed_concl, ed_status
                                )
                                st.success("Alterações salvas com sucesso!")
                                time.sleep(0.7)
                                st.rerun()
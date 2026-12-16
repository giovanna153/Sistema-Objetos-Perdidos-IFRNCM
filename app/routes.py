from flask import render_template, request, redirect, url_for, flash, session
from flask_login import login_user, login_required, logout_user, current_user
from secrets import token_urlsafe


from app import app, db


from app.models.usuario import Usuario
from app.models.objeto import Objeto
from app.models.categoria import Categoria
from app.models.devolucao import Devolucao
from app.models.local import Local

from app.forms.cadastro_form import CadastroForm
from app.forms.login_form import LoginForm
from app.forms.objeto_form import ObjetoForm
from app.forms.devolucao_form import DevolucaoForm


from app.services.objeto_service import cadastrar_objeto
from app.services.objeto_listagem_service import listar_objetos
from app.services.devolucao_service import cadastrar_devolucao
from app.services.devolucao_service import (cadastrar_devolucao, listar_devolucoes)
from app.services.autenticacao_suap import SuapAuthenticationService
from app.services.autenticacao import AuthenticationService
from app.services.storage_service import enviar_foto



import os
from werkzeug.utils import secure_filename


@app.route('/')
def index():
    objetos = listar_objetos()
    return render_template('index.html', objetos=objetos)


@app.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
       email = form.email.data
       senha = form.senha.data
       usuario = Usuario.query.filter_by(email=email).first()
       
       if usuario and usuario.check_senha(senha):


           login_user(usuario)
           
           flash("Login realizado com sucesso!", "success")
           return redirect(url_for('dashboard'))
       else:
           flash("Email ou senha incorretos.", "error")


    return render_template('login.html', form=form)


@app.route("/logout")
@login_required
def logout():
    try:
        logout_user()
        flash("Logout realizado com sucesso!", "success")
        return redirect(url_for("index"))
    except Exception:
        flash("Ocorreu um erro ao fazer logout. Tente novamente.", "error")
        return redirect(url_for("dashboard"))




@app.route("/dashboard")
@login_required
def dashboard():

    total_objetos = Objeto.query.count()

    total_disponiveis = Objeto.query.filter(
        ~Objeto.devolucao.has()
    ).count()

    total_devolvidos = Devolucao.query.count()

    ultimos_objetos = Objeto.query.order_by(
        Objeto.id.desc()
    ).limit(5).all()

    ultimas_devolucoes = Devolucao.query.order_by(
        Devolucao.data_devolucao.desc()
    ).limit(5).all()

    return render_template(
        "dashboard.html",
        total_objetos=total_objetos,
        total_disponiveis=total_disponiveis,
        total_devolvidos=total_devolvidos,
        ultimos_objetos=ultimos_objetos,
        ultimas_devolucoes=ultimas_devolucoes
    )


@app.route("/objetos/cadastrar", methods=["GET", "POST"])
@login_required
def cadastrar_novo_objeto():
    form = ObjetoForm()


    categorias = Categoria.query.order_by(Categoria.nome).all()
    form.categoria_id.choices = [
        (categoria.id, categoria.nome)
        for categoria in categorias
    ]


    locais_iniciais = [
        "Prédio principal",
        "Vivência",
        "Prédio anexo",
        "Núcleo",
        "Ginásio"
    ]


    for nome in locais_iniciais:
        local_existente = Local.query.filter_by(nome=nome).first()


        if not local_existente:
            db.session.add(Local(nome=nome))


    db.session.commit()


    locais = Local.query.order_by(Local.nome).all()
    form.local_id.choices = [
        (local.id, local.nome)
        for local in locais
    ]


    if form.validate_on_submit():
        caminho_foto = None


        try:
            arquivo = request.files.get("foto_camera")

            if not arquivo or not arquivo.filename:
                arquivo = request.files.get("foto_galeria")

            

            if arquivo and arquivo.filename:
                extensao = os.path.splitext(arquivo.filename)[1].lower()

                if extensao not in [".jpg", ".jpeg", ".png"]:
                    flash("Selecione uma imagem JPG ou PNG.", "error")
                    return render_template("cadastrar.html", form=form)

                

                caminho_foto = enviar_foto(arquivo, current_user.id)

            cadastrar_objeto(
                form,
                usuario_id=current_user.id,
                foto=caminho_foto
            )

            flash("Objeto cadastrado com sucesso!", "success")
            return redirect(url_for("dashboard"))

        except Exception as erro:
            db.session.rollback()
            import traceback
            print("ERRO AO CADASTRAR OBJETO:", repr(erro), flush=True)
            traceback.print_exc()
            flash("Não foi possível cadastrar o objeto.", "error")

    return render_template("cadastrar.html", form=form)


@app.route("/criar-categorias")
def criar_categorias():
    categorias_iniciais = [
        "Eletrônicos",
        "Documentos",
        "Acessórios",
        "Material escolar",
        "Roupas",
        "Chaves",
        "Outros"
    ]


    for nome in categorias_iniciais:
        categoria = Categoria.query.filter_by(nome=nome).first()


        if not categoria:
            db.session.add(Categoria(nome=nome))


    db.session.commit()


    categorias = Categoria.query.all()
    return str([categoria.nome for categoria in categorias])


@app.route("/objetos", methods=["GET"])
def listar_objetos_cadastrados():
    recentes = request.args.get("recentes") == "7"
    categoria = request.args.get("categoria", "todos")
    local = request.args.get("local", "todos")

    # Identificar a página solicitada
    pagina = request.args.get("page", 1, type=int)

    objetos = listar_objetos(
        dias=7 if recentes else None,
        categoria=categoria,
        local=local,
        pagina=pagina
    )

    return render_template(
        "objetos.html",
        objetos=objetos,
        recentes=recentes,
        categoria_selecionada=categoria,
        local_selecionado=local
    )


@app.route('/devolucao', methods=['GET', 'POST'])
@login_required
def devolucao():

    form = DevolucaoForm()
    devolucao_registrada = None

    objetos = Objeto.query.outerjoin(Devolucao).filter(
        Devolucao.id.is_(None)
    ).all()

    form.objeto_id.choices = [
        (
            objeto.id,
            f"{objeto.nome_objeto} — "
            f"{objeto.categoria.nome} — "
            f"{objeto.local.nome} — "
            f"Encontrado em {objeto.data.strftime('%d/%m/%Y')}"
        )
        for objeto in objetos
    ]

    if request.method == 'GET':
        objeto_id = request.args.get('objeto_id', type=int)

        if objeto_id is not None:
            form.objeto_id.data = objeto_id

    objeto_selecionado = next(
        (
            objeto for objeto in objetos
            if objeto.id == form.objeto_id.data
        ),
        None
    )

    if request.method == 'GET' and request.args.get('objeto_id', type=int):
        if objeto_selecionado is None:
            flash(
                'Este objeto não está disponível para devolução.',
                'warning'
            )

    if form.validate_on_submit():

        if objeto_selecionado is None:
            flash(
                'Este objeto não está disponível para devolução.',
                'warning'
            )
        else:
            try:
                devolucao_registrada = cadastrar_devolucao(form)

                flash(
                    'Devolução registrada com sucesso!',
                    'success'
                )

                return render_template(
                    'devolucao.html',
                    form=form,
                    devolucao_registrada=devolucao_registrada,
                    objeto_selecionado=objeto_selecionado,
                    objetos=objetos
                )

            except Exception as erro:
                db.session.rollback()

                print(
                    "ERRO AO CADASTRAR DEVOLUÇÃO:",
                    repr(erro)
                )

                flash(
                    'Não foi possível registrar a devolução.',
                    'error'
                )

    return render_template(
        'devolucao.html',
        form=form,
        devolucao_registrada=devolucao_registrada,
        objeto_selecionado=objeto_selecionado,
        objetos=objetos
    )



@app.route('/admin/devolucoes')
@login_required
def historico_devolucoes():

    devolucoes = listar_devolucoes()

    return render_template(
        'objeto_devolvidos.html',
        devolucoes=devolucoes
    )

@app.route('/login-suap')
def login_suap():
    state = token_urlsafe(32)
    redirect_uri = request.host_url.rstrip('/') + url_for('suap_callback')
    session['suap_oauth_state'] = state
    return redirect(SuapAuthenticationService.authorization_url(state, redirect_uri))


@app.route('/suap/callback')
def suap_callback():
    state = session.pop('suap_oauth_state', None)
    if request.args.get('error') or not state or state != request.args.get('state', ''):
        flash('Falha na autenticação do SUAP.', 'warning')
        return redirect(url_for('login'))

    # codigo de acesso temporario
    code = request.args.get('code')
    if not code:
        flash('Código de autorização do SUAP não recebido.', 'warning')
        return redirect(url_for('login'))

    redirect_uri = request.host_url.rstrip('/') + url_for('suap_callback')
    tokens = SuapAuthenticationService.exchange_code(code, redirect_uri)

    if not tokens or not tokens.get('access_token'):
        flash('Não foi possível obter o token do SUAP.', 'warning')
        return redirect(url_for('login'))

    dados = SuapAuthenticationService.meus_dados(tokens['access_token'])

    if dados.get("tipo_vinculo") != "Aluno":
        if AuthenticationService.login_suap(dados) is None:
            flash('Não foi possível vincular esta conta SUAP a um usuário local.', 'warning')
            return redirect(url_for('login'))

        return redirect(url_for("dashboard"))
    else:
        flash('A área autenticada está habilitada somente para servidores.', 'warning')
        return redirect(url_for('index'))




@app.route("/objetos/editar/<int:id>", methods=["GET", "POST"])
@login_required
def editar_objeto(id):

    objeto = Objeto.query.get_or_404(id)
    form = ObjetoForm()

    # Carregar categorias
    categorias = Categoria.query.order_by(Categoria.nome).all()
    form.categoria_id.choices = [
        (categoria.id, categoria.nome)
        for categoria in categorias
    ]

    # Carregar locais
    locais = Local.query.order_by(Local.nome).all()
    form.local_id.choices = [
        (local.id, local.nome)
        for local in locais
    ]

    # Preencher formulário com os dados atuais
    if request.method == "GET":
        form.nome.data = objeto.nome_objeto
        form.descricao.data = objeto.descricao
        form.data.data = objeto.data
        form.local_id.data = objeto.local_id
        form.detalhes_local.data = objeto.detalhes_local
        form.categoria_id.data = objeto.categoria_id
        form.nome_encontrou.data = objeto.nome_encontrou
        form.matricula.data = objeto.matricula
        form.turma.data = objeto.turma

    if form.validate_on_submit():
        try:
            objeto.nome_objeto = form.nome.data
            objeto.descricao = form.descricao.data
            objeto.data = form.data.data
            objeto.local_id = form.local_id.data
            objeto.detalhes_local = form.detalhes_local.data
            objeto.categoria_id = form.categoria_id.data
            objeto.nome_encontrou = form.nome_encontrou.data
            objeto.matricula = form.matricula.data
            objeto.turma = form.turma.data

            # Atualizar foto somente se uma nova for enviada
            arquivo = form.foto.data

            if arquivo and arquivo.filename:
                extensao = os.path.splitext(
                    arquivo.filename
                )[1].lower()

                if extensao not in [".jpg", ".jpeg", ".png"]:
                    flash("Selecione uma imagem JPG ou PNG.", "error")
                    return render_template(
                        "editar_objeto.html",
                        form=form,
                        objeto=objeto
                    )

                objeto.foto = enviar_foto(
                    arquivo,
                    current_user.id
                )

            db.session.commit()

            flash("Objeto atualizado com sucesso!", "success")

            return redirect(url_for("listar_objetos_cadastrados"))

        except Exception as erro:
            db.session.rollback()

            print("ERRO AO EDITAR OBJETO:", repr(erro), flush=True)

            flash("Não foi possível editar o objeto.", "error")

    return render_template(
        "editar_objeto.html",
        form=form,
        objeto=objeto
    )

@app.route("/objetos/excluir/<int:id>", methods=["POST"])
@login_required
def excluir_objeto(id):
    objeto = Objeto.query.get_or_404(id)

    try:
        db.session.delete(objeto)
        db.session.commit()

        flash("Objeto excluído com sucesso!", "success")

    except Exception as erro:
        db.session.rollback()
        print("ERRO AO EXCLUIR OBJETO:", repr(erro), flush=True)
        flash("Não foi possível excluir o objeto.", "error")

    return redirect(url_for("dashboard"))
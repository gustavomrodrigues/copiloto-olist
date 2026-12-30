from copiloto_olist.classificador import Classificador, criar_modelo, pesos_das_palavras

RECLAMACOES = ["não recebi o produto", "não gostei, veio com defeito"] * 10
ELOGIOS = ["gostei muito do produto", "ótimo, recebi antes do prazo"] * 10


def treinar():
    textos = RECLAMACOES + ELOGIOS
    rotulos = [True] * len(RECLAMACOES) + [False] * len(ELOGIOS)
    return criar_modelo().fit(textos, rotulos)


def test_reclamacao_tem_probabilidade_maior_que_elogio():
    modelo = treinar()
    reclamacao, elogio = modelo.predict_proba(["não recebi", "gostei muito"])[:, 1]
    assert reclamacao > 0.5 > elogio


def test_o_par_nao_gostei_puxa_para_reclamacao():
    puxam, _ = pesos_das_palavras(treinar(), quantas=30)
    assert "não gostei" in dict(puxam)


def test_salvar_e_carregar_devolve_o_mesmo_classificador(tmp_path):
    original = Classificador(treinar(), limiar=0.3)
    caminho = tmp_path / "modelos" / "classificador.joblib"

    original.salvar(caminho)
    carregado = Classificador.carregar(caminho)

    assert carregado.limiar == 0.3
    texto = "não recebi"
    assert carregado.probabilidade(texto) == original.probabilidade(texto)

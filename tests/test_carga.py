from copiloto_olist.carga import ler_csv, vazio_para_none


def test_texto_continua_igual():
    assert vazio_para_none("SP") == "SP"


def test_vazio_vira_none():
    assert vazio_para_none("") is None


def test_ler_csv_converte_campo_vazio(tmp_path):
    caminho = tmp_path / "pedidos.csv"
    caminho.write_text("order_id,entrega\nA1,2018-05-10\nB2,\n", encoding="utf-8")

    linhas = ler_csv(caminho)

    assert linhas == [
        {"order_id": "A1", "entrega": "2018-05-10"},
        {"order_id": "B2", "entrega": None},
    ]

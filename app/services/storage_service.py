
import os
import uuid

from supabase import create_client
from config import Config


supabase = create_client(
    Config.SUPABASE_URL,
    Config.SUPABASE_KEY
)


def enviar_foto(arquivo, usuario_id):
    if not arquivo or not arquivo.filename:
        return None

    extensao = os.path.splitext(arquivo.filename)[1].lower()

    if extensao not in [".jpg", ".jpeg", ".png"]:
        raise ValueError("Formato de imagem inválido.")

    nome_arquivo = f"{usuario_id}/{uuid.uuid4()}{extensao}"

    conteudo = arquivo.read()

    supabase.storage.from_("objetos").upload(
        path=nome_arquivo,
        file=conteudo,
        file_options={
            "content-type": arquivo.mimetype,
            "upsert": "false"
        }
    )

    resultado = supabase.storage.from_("objetos").get_public_url(
        nome_arquivo
    )

    return resultado
